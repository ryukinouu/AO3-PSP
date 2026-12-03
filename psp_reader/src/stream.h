/*
 * File access for chapter text.
 *
 * Chapters are never loaded whole.  Two small readers cover everything the
 * reader needs:
 *
 *   Stream   sequential, with look-ahead; used once per chapter by the
 *            layout pass to index the file.
 *   Window   random access through one sliding buffer; used while reading to
 *            fetch the bytes of the handful of lines that are on screen.
 *
 * A Window does not keep the file open between refills.  On a real PSP, file
 * handles on the memory stick do not survive suspend/resume, and a reader is
 * exactly the kind of app that gets put to sleep mid-chapter.
 */
#ifndef AO3_STREAM_H
#define AO3_STREAM_H

#include <stdio.h>

#include "common.h"

#define STREAM_BUF_SIZE 8192
#define WINDOW_SIZE     (48 * 1024)

typedef struct {
    FILE *fp;
    uint32_t base;          /* file offset of buf[0] */
    int len;                /* valid bytes in buf */
    int pos;                /* read position inside buf */
    bool eof;               /* the file has no bytes beyond buf */
    uint8_t buf[STREAM_BUF_SIZE];
} Stream;

bool stream_open(Stream *s, const char *path);
void stream_close(Stream *s);

/* Make at least `n` bytes available at the read position (fewer at end of
 * file).  Returns how many are available.  n must be <= STREAM_BUF_SIZE / 2. */
int stream_ensure(Stream *s, int n);

static inline const uint8_t *stream_ptr(const Stream *s) { return s->buf + s->pos; }
static inline uint32_t stream_tell(const Stream *s) { return s->base + (uint32_t)s->pos; }
static inline void stream_skip(Stream *s, int n) { s->pos += n; }
/* Next byte without consuming it, or -1 at end of file. */
static inline int stream_peek(Stream *s)
{
    if (s->pos >= s->len && stream_ensure(s, 1) < 1) return -1;
    return s->buf[s->pos];
}

typedef struct {
    char path[PATH_MAX_LEN];
    uint32_t start;         /* file offset of data[0] */
    uint32_t len;           /* valid bytes */
    uint32_t file_size;
    uint8_t *data;          /* WINDOW_SIZE bytes, heap allocated */
} Window;

bool window_open(Window *w, const char *path);
void window_close(Window *w);
/* Pointer to `len` bytes at file offset `off`, or NULL if they cannot be
 * read.  The pointer is valid until the next window_get(). */
const uint8_t *window_get(Window *w, uint32_t off, uint32_t len);

#endif
