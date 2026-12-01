/* The Python adapter passes contiguous rows in the orders documented below. */
#include <math.h>
#include <stddef.h>
#include <stdint.h>

/* Phase row: throughput, enforced watts, SM MHz, fraction throttled. */
int triage_diagnose(const double phases[3][4], double *loss_pct)
{
    const double *base = phases[0], *cap = phases[1], *restored = phases[2];
    for (int i = 0; i < 3; i++) {
        for (int j = 0; j < 4; j++) {
            double v = phases[i][j];
            if (!isfinite(v) || (j == 3 ? (v < 0 || v > 1) : v <= 0))
                return -1;
        }
    }
    *loss_pct = 100.0 * (1.0 - cap[0] / base[0]);
    return cap[0] <= base[0] * 0.95 && cap[1] < base[1] &&
           cap[2] < base[2] && cap[3] > base[3] && restored[1] == base[1] &&
           restored[0] >= base[0] * 0.95 && restored[0] <= base[0] * 1.05;
}

/* Sample row: monotonic seconds, power-cap microseconds, watts, MHz. */
const char *triage_phase(const double rows[][4], size_t count, uint64_t iterations,
                         double elapsed, double result[4])
{
    if (count < 2 || !isfinite(elapsed) || elapsed <= 0 || iterations == 0)
        return "Insufficient measurement interval";
    double clocks = 0;
    for (size_t i = 0; i < count; ++i) {
        const double *row = rows[i];
        for (int j = 0; j < 4; j++)
            if (!isfinite(row[j])) return "Non-finite sample";
        if (row[1] < 0 || row[2] <= 0 || row[3] <= 0) return "Invalid telemetry";
        if (row[2] != rows[0][2]) return "Enforced limit changed within a phase";
        if (i && (row[0] <= rows[i-1][0] || row[1] < rows[i-1][1]))
            return "Clock counter or time discontinuity";
        clocks += row[3];
    }
    const double *last = rows[count - 1];
    double fraction = (last[1] - rows[0][1]) / ((last[0] - rows[0][0]) * 1e6);
    if (fraction > 1) return "Counter delta outside measurement interval";
    result[0] = iterations / elapsed;
    result[1] = rows[0][2];
    result[2] = clocks / count;
    result[3] = fraction;
    return NULL;
}

void triage_reference(int64_t answers[1024])
{
    for (int64_t i = 0; i < 1024; ++i) answers[i] = i * i + 3;
}
