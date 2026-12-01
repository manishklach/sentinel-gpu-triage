/* Linux counter collection for the Python orchestration layer.
 * All returned objects are owned references. put() consumes its value. */
#define _GNU_SOURCE
#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <ctype.h>
#include <errno.h>
#include <glob.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int put(PyObject *dict, const char *key, PyObject *value)
{
    if (!value) return -1;
    int rc = PyDict_SetItemString(dict, key, value);
    Py_DECREF(value);
    return rc;
}

static PyObject *unavailable(const char *reason)
{
    return Py_BuildValue("{s:s,s:s}", "status", "unavailable", "reason", reason);
}

static PyObject *observed(PyObject *values)
{
    if (!values) return NULL;
    return Py_BuildValue("{s:s,s:N}", "status", "observed", "values", values);
}

static const char *const cpu[] = {"user","nice","system","idle","iowait","irq","softirq","steal","guest","guest_nice",NULL};
static const char *const net[] = {"rx_bytes","rx_packets","rx_errors","rx_dropped","rx_fifo","rx_frame",
    "rx_compressed","rx_multicast","tx_bytes","tx_packets","tx_errors","tx_dropped","tx_fifo","tx_collisions","tx_carrier","tx_compressed",NULL};
static const char *const disk[] = {"reads","reads_merged","sectors_read","read_ms","writes","writes_merged",
    "sectors_written","write_ms","in_flight","io_ms","weighted_io_ms","discards","discards_merged",
    "sectors_discarded","discard_ms","flushes","flush_ms",NULL};
static const char spaces[] = " \t\r\n";

static PyObject *integer(char *token)
{
    if (!token) {
        PyErr_SetString(PyExc_ValueError, "Missing counter");
        return NULL;
    }
    return PyLong_FromString(token, NULL, 10);
}

static PyObject *fields(char *rest, const char *const *names)
{
    PyObject *row = PyDict_New();
    if (!row) return NULL;
    for (; *names; ++names) {
        char *v = strtok_r(NULL, spaces, &rest);
        if (!v) break; /* Older kernels export fewer columns. */
        if (put(row, *names, integer(v)) < 0) {
            Py_DECREF(row);
            return NULL;
        }
    }
    return row;
}

enum layout { CPU, NETWORK, BLOCK, PAIRS };

static int parse_row(PyObject *rows, char *line, enum layout kind)
{
    char *rest = NULL;
    if (kind == NETWORK) {
        char *colon = strrchr(line, ':');
        if (!colon) return 0; /* procfs headers */
        *colon = 0;
        char *name = strtok_r(line, spaces, &rest);
        rest = colon + 1;
        if (name) return put(rows, name, fields(rest, net));
        return 0;
    }
    char *key = strtok_r(line, spaces, &rest);
    if (!key) return 0;
    if (kind == BLOCK) {
        strtok_r(NULL, spaces, &rest); /* minor */
        char *name = strtok_r(NULL, spaces, &rest);
        if (name) return put(rows, name, fields(rest, disk));
        PyErr_SetString(PyExc_ValueError, "Missing block device");
        return -1;
    }
    if (kind == CPU) {
        if (!strcmp(key, "cpu") || (!strncmp(key, "cpu", 3) && isdigit((unsigned char)key[3])))
            return put(rows, key, fields(rest, cpu));
        if (strcmp(key,"ctxt") && strcmp(key,"processes") && strcmp(key,"procs_running") && strcmp(key,"procs_blocked"))
            return 0;
    }
    size_t len = strlen(key);
    if (key[len-1] == ':') key[len-1] = 0;
    return put(rows, key, integer(strtok_r(NULL, spaces, &rest)));
}

static PyObject *table(const char *path, enum layout kind)
{
    FILE *fp = fopen(path, "r");
    if (!fp) return unavailable(strerror(errno));
    PyObject *rows = PyDict_New();
    char *line = NULL;
    size_t capacity = 0;
    while (rows && getline(&line, &capacity, fp) >= 0) {
        if (parse_row(rows, line, kind) < 0) { Py_CLEAR(rows); break; }
    }
    int err = ferror(fp) ? errno : 0;
    free(line);
    fclose(fp);
    if (PyErr_ExceptionMatches(PyExc_ValueError)) {
        PyErr_Clear();
        return unavailable("Invalid numeric counter");
    }
    if (err && rows) { Py_DECREF(rows); return unavailable(strerror(err)); }
    return observed(rows);
}

static PyObject *proc_tables(PyObject *self, PyObject *args)
{
    (void)self;
    const char *root;
    if (!PyArg_ParseTuple(args, "s", &root)) return NULL;
    static const struct { const char *name, *file; enum layout kind; } sources[] = {
        {"cpu_ticks","stat",CPU}, {"net","net/dev",NETWORK}, {"block","diskstats",BLOCK},
        {"vm","vmstat",PAIRS}, {"meminfo","meminfo",PAIRS}
    };
    PyObject *result = PyDict_New();
    if (!result) return NULL;
    for (size_t i=0; i<sizeof(sources)/sizeof(*sources); ++i) {
        char *path;
        if (asprintf(&path,"%s/%s",root,sources[i].file)<0) { Py_DECREF(result); return PyErr_NoMemory(); }
        int rc = put(result,sources[i].name,table(path,sources[i].kind));
        free(path);
        if (rc<0) { Py_DECREF(result); return NULL; }
    }
    return result;
}

static PyObject *text_file(const char *path)
{
    FILE *fp = fopen(path, "r");
    if (!fp) return unavailable(strerror(errno));
    char *buf = NULL;
    size_t cap = 0;
    ssize_t size = getdelim(&buf, &cap, '\0', fp);
    int err = ferror(fp) ? errno : 0;
    fclose(fp);
    PyObject *value = NULL;
    if (!err) {
        const char *p = buf ? buf : "";
        if (size < 0) size = 0;
        while (size && isspace((unsigned char)*p)) { ++p; --size; }
        while (size && isspace((unsigned char)p[size-1])) --size;
        value = PyUnicode_DecodeUTF8(p,size,"replace");
    }
    free(buf);
    return err ? unavailable(strerror(err)) : observed(value);
}

static PyObject *sysfs_fields(PyObject *self, PyObject *args)
{
    (void)self;
    const char *root;
    PyObject *patterns;
    if (!PyArg_ParseTuple(args,"sO!",&root,&PyList_Type,&patterns)) return NULL;
    PyObject *result = PyDict_New();
    if (!result) return NULL;
    for (Py_ssize_t i=0; i<PyList_GET_SIZE(patterns); ++i) {
        const char *pattern = PyUnicode_AsUTF8(PyList_GET_ITEM(patterns,i));
        if (!pattern) { Py_DECREF(result); return NULL; }
        char *path;
        if (asprintf(&path,"%s/%s",root,pattern)<0) { Py_DECREF(result); return PyErr_NoMemory(); }
        glob_t matches = {0};
        int status = glob(path,GLOB_NOSORT,NULL,&matches);
        free(path);
        if (status != 0 && status != GLOB_NOMATCH) {
            globfree(&matches); Py_DECREF(result);
            return PyErr_Format(PyExc_OSError,"Cannot enumerate sysfs pattern %s",pattern);
        }
        for (size_t j=0; j<matches.gl_pathc; ++j) {
            const char *file = matches.gl_pathv[j];
            if (put(result,file+strlen(root)+1,text_file(file))<0) {
                globfree(&matches); Py_DECREF(result); return NULL;
            }
        }
        globfree(&matches);
    }
    return result;
}

static PyMethodDef methods[] = {
    {"proc_tables",proc_tables,METH_VARARGS,"Read CPU, block, network, VM and memory counters."},
    {"sysfs_fields",sysfs_fields,METH_VARARGS,"Read a family of kernel attributes."},
    {NULL,NULL,0,NULL}
};
static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, .m_name="_linux_metrics", .m_size=-1, .m_methods=methods
};
PyMODINIT_FUNC PyInit__linux_metrics(void) { return PyModule_Create(&module); }
