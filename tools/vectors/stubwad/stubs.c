/* Minimal stand-ins so Chocolate Doom 3.1.1's unmodified w_wad.c links in a harness: plain stdio file access,
 * malloc for the zone, abort on I_Error. Nothing here changes how w_wad.c parses or looks up lumps. */
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "doomtype.h"
#include "w_file.h"
#include "z_zone.h"

void I_Error(const char *error, ...) { va_list a; va_start(a, error); vfprintf(stderr, error, a); va_end(a); fputc('\n', stderr); exit(2); }
void *I_Realloc(void *ptr, size_t size) { void *p = realloc(ptr, size); if (!p && size) I_Error("I_Realloc failed"); return p; }
void *Z_Malloc(int size, int tag, void *ptr) { void *p = malloc(size); if (ptr) *(void **) ptr = p; return p; }
void Z_Free(void *ptr) { free(ptr); }
void Z_ChangeTag2(void *ptr, int tag, const char *file, int line) { }
void V_BeginRead(size_t nbytes) { }
const char *M_BaseName(const char *path) { const char *s = strrchr(path, '/'); return s ? s + 1 : path; }

typedef struct { wad_file_t wad; FILE *f; } stdio_wad_t;
extern wad_file_class_t stdc_wad_file;
wad_file_t *W_OpenFile(const char *path) {
    FILE *f = fopen(path, "rb"); if (!f) return NULL;
    stdio_wad_t *w = malloc(sizeof *w); w->f = f; w->wad.file_class = &stdc_wad_file; w->wad.mapped = NULL;
    fseek(f, 0, SEEK_END); w->wad.length = ftell(f); w->wad.path = strdup(path); return &w->wad;
}
void W_CloseFile(wad_file_t *wad) { fclose(((stdio_wad_t *) wad)->f); free(wad); }
size_t W_Read(wad_file_t *wad, unsigned int offset, void *buffer, size_t len) {
    FILE *f = ((stdio_wad_t *) wad)->f; fseek(f, offset, SEEK_SET); return fread(buffer, 1, len, f);
}
wad_file_class_t stdc_wad_file;
void M_ExtractFileBase(const char *path, char *dest) { I_Error("M_ExtractFileBase: only for single-lump files, not used for a .wad"); }
