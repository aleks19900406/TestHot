#ifndef _SCRIPTS_RESOURCES_CGI_VERSION_H_
#define _SCRIPTS_RESOURCES_CGI_VERSION_H_

#endif // _SCRIPTS_RESOURCES_CGI_VERSION_H_

/**
 * @file ScSolutionVersion.h
 * @brief Version header
 * @version 0.1.0
 */
#ifndef _CGI_VERSION
#define _CGI_VERSION

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C"
{
#endif

typedef struct cgi_version_
{
    const char string[16];
    uint8_t major;
    uint8_t minor;
    uint8_t patch;
    uint8_t tweak;
} cgi_version_t;

#ifdef __cplusplus
}
#endif

#endif //_CGI_VERSION
