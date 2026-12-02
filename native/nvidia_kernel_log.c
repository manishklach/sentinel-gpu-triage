/* Read a non-destructive Linux kernel-ring snapshot, or filter saved kernel logs. */
#define _GNU_SOURCE
#include <errno.h>
#include <stdlib.h>
#include <string.h>
#include <sys/klog.h>
#include "json_string.h"

enum { MAX_RING = 4*1024*1024 };

static int matches(const char *s)
{
    const char *const terms[]={"NVRM","Xid","SXid","NVLink","NVSwitch","nvidia","AER:","PCIe Bus Error"};
    for (size_t i=0;i<sizeof(terms)/sizeof(terms[0]);++i)
        if (strcasestr(s,terms[i])) return 1;
    return 0;
}

static int filter(FILE *input,const char *source,int bounded)
{
    char *line=NULL;
    size_t size=0;
    unsigned long count=0;
    ssize_t length;
    while ((length=getline(&line,&size,input))>=0) {
        while (length && (line[length-1]=='\n' || line[length-1]=='\r')) line[--length]=0;
        if (!matches(line)) continue;
        printf("{\"kind\":\"kernel_log\",\"message\":"); json_string(line); puts("}");
        ++count;
    }
    free(line);
    if (ferror(input)) { perror("kernel log input"); return 1; }
    printf("{\"kind\":\"log_summary\",\"source\":"); json_string(source);
    printf(",\"matches\":%lu,\"ring_capacity_exceeds_read_limit\":%s}\n",count,bounded?"true":"false");
    return fflush(stdout)==EOF;
}

int main(int argc,char **argv)
{
    if (argc==2 && strcmp(argv[1],"--stdin")==0) return filter(stdin,"stdin",0);
    if (argc!=1) { fprintf(stderr,"usage: nvidia-kernel-log [--stdin]\n"); return 2; }
    int capacity=klogctl(10,NULL,0); /* SYSLOG_ACTION_SIZE_BUFFER */
    if (capacity<0) goto unavailable;
    int limit=capacity>MAX_RING?MAX_RING:capacity;
    char *buffer=malloc((size_t)limit+1);
    if (!buffer) { perror("ring buffer allocation"); return 1; }
    int n=klogctl(3,buffer,limit); /* SYSLOG_ACTION_READ_ALL leaves the ring intact */
    if (n<0) { int code=errno; free(buffer); errno=code; goto unavailable; }
    buffer[n]=0;
    FILE *input=fmemopen(buffer,(size_t)n,"r");
    if (!input) { perror("ring buffer stream"); free(buffer); return 1; }
    int status=filter(input,"linux_kernel_ring",capacity>MAX_RING);
    fclose(input); free(buffer);
    return status;
unavailable:
    printf("{\"kind\":\"log_unavailable\",\"source\":\"linux_kernel_ring\",\"errno\":%d,\"reason\":",errno);
    json_string(strerror(errno)); puts("}");
    return 1;
}
