/**
 * @file ScSolutionVersion.h
 * @brief Version header
 * @version 0.1.0
 */
#ifndef _SC_SOLUTION_VERSION
#define _SC_SOLUTION_VERSION

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C"
{
#endif

typedef struct sc_solution_version_
{
    const char string[48];
    const char prerelease[12];
    const char buildmetadata[20];
    uint8_t major;
    uint8_t minor;
    uint8_t patch;
    bool is_dirty;
} sc_solution_version_t;

#ifdef __cplusplus
}
#endif

#endif //_SC_SOLUTION_VERSION
