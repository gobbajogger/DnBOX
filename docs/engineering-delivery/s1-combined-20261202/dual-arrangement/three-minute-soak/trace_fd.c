/* Only redirects the benchmark-created output trace to an inherited anonymous
 * file. No guest code, clocks, input or witness logic are touched. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
static int redirect(const char *p,int flags,mode_t mode) {
  const char *path=getenv("DNBOX_PRIVATE_TRACE_PATH"), *fd=getenv("DNBOX_PRIVATE_TRACE_FD");
  if(path&&fd&&p&&!strcmp(path,p)){
    if((flags&(O_CREAT|O_EXCL|O_ACCMODE))!=(O_CREAT|O_EXCL|O_WRONLY)){errno=EINVAL;return -1;}
    char *end; long i=strtol(fd,&end,10);
    if(*end||i<3||i>2147483647L){errno=EINVAL;return -1;}
    int x=fcntl((int)i,F_DUPFD_CLOEXEC,3);
    if(x>=0 && (ftruncate(x,0)||lseek(x,0,SEEK_SET)<0)){int e=errno;close(x);errno=e;return -1;}
    return x;
  }
  return (int)syscall(SYS_openat,AT_FDCWD,p,flags,mode);
}
#define OPEN(n) int n(const char *p,int f,...) {mode_t m=0;if(f&O_CREAT || (f&O_TMPFILE)==O_TMPFILE){va_list a;va_start(a,f);m=va_arg(a,mode_t);va_end(a);}return redirect(p,f,m);}
OPEN(open)
OPEN(open64)
