#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <sys/time.h>
#include "common.h"
#include "array_defs.h"
#include <omp.h>
#define ceild(n,d)  ceil(((double)(n))/((double)(d)))
#define floord(n,d) floor(((double)(n))/((double)(d)))
#define max(x,y) ((x) > (y)? (x) : (y))
#define min(x,y) ((x) < (y)? (x) : (y))

/*
 * This is an executable test containing a number of loops to measure
 * the performance of a compiler. Arrays' length is LEN_1D by default
 * and if you want a different array length, you should replace every
 * LEN_1D by your desired number which must be a multiple of 40. If you
 * want to increase the number of loop calls to have a longer run time
 * you have to manipulate the constant value iterations. There is a dummy
 * function called in each loop to make all computations appear required.
 * The time to execute this function is included in the time measurement
 * for the output but it is neglectable.
 *
 *  The output includes three columns:
 *    Loop:        The name of the loop
 *    Time(Sec):     The time in seconds to run the loop
 *    Checksum:    The checksum calculated when the test has run
 *
 * In this version of the codelets arrays are static type.
 *
 * All functions/loops are taken from "TEST SUITE FOR VECTORIZING COMPILERS"
 * by David Callahan, Jack Dongarra and David Levine except those whose
 * functions' name have 4 digits.
 */



// array definitions
__attribute__((aligned(ARRAY_ALIGNMENT))) real_t flat_2d_array[LEN_2D*LEN_2D];

__attribute__((aligned(ARRAY_ALIGNMENT))) real_t x[LEN_1D];

__attribute__((aligned(ARRAY_ALIGNMENT))) real_t a[LEN_1D],b[LEN_1D],c[LEN_1D],d[LEN_1D],e[LEN_1D],
                                   aa[LEN_2D][LEN_2D],bb[LEN_2D][LEN_2D],cc[LEN_2D][LEN_2D],tt[LEN_2D][LEN_2D];

__attribute__((aligned(ARRAY_ALIGNMENT))) int indx[LEN_1D];

real_t* __restrict__ xx;
real_t* yy;


real_t s176(struct args_t * func_args)
{

//    symbolics
//    convolution

    initialise_arrays(__func__);
    func_args->c1 = omp_get_wtime();

    int m = LEN_1D/2;
  int t1, t2, t3, t4, t5, t6;
 int lb, ub, lbp, ubp, lb2, ub2;
 register int lbv, ubv;
/* Start of CLooG code */
for (t1=0;t1<=floord(iterations-1,8);t1++) {
  for (t2=0;t2<=floord(m,32);t2++) {
    if ((m >= 1) && (t2 == 0)) {
      for (t3=32*t1;t3<=min(4*iterations-1,32*t1+31);t3++) {
        for (t6=0;t6<=LEN_1D-1;t6++) {
          a[0] += b[0 +m-t6-1] * c[t6];;
        }
        dummy(a, b, c, d, e, aa, bb, cc, 0.);;
        for (t4=1;t4<=min(31,m-1);t4++) {
          for (t6=0;t6<=LEN_1D-1;t6++) {
            a[t4] += b[t4+m-t6-1] * c[t6];;
          }
        }
      }
    }
    if ((t2 >= 1) && (t2 <= floord(m-1,32))) {
      for (t3=32*t1;t3<=min(4*iterations-1,32*t1+31);t3++) {
        for (t4=32*t2;t4<=min(m-1,32*t2+31);t4++) {
          for (t6=0;t6<=LEN_1D-1;t6++) {
            a[t4] += b[t4+m-t6-1] * c[t6];;
          }
        }
      }
    }
    if ((m == 0) && (t2 == 0)) {
      for (t3=32*t1;t3<=min(4*iterations-1,32*t1+31);t3++) {
        dummy(a, b, c, d, e, aa, bb, cc, 0.);;
      }
    }
  }
  if (m <= -1) {
    for (t3=32*t1;t3<=min(4*iterations-1,32*t1+31);t3++) {
      dummy(a, b, c, d, e, aa, bb, cc, 0.);;
    }
  }
}
/* End of CLooG code */

    func_args->c2 = omp_get_wtime();
    return calc_checksum(__func__);
}

typedef real_t(*test_function_t)(struct args_t *);

void time_function(test_function_t vector_func, void * arg_info)
{
    struct args_t func_args = {.arg_info=arg_info};

    double result = vector_func(&func_args);

    double tic=func_args.c1;
    double toc=func_args.c2;
    double taken = toc-tic;

    printf("%lf\t%lf\n", taken, result);
}

int main(int argc, char ** argv){
    int n1 = 1;
    int n3 = 1;
    int* ip;
    real_t s1,s2;
    init(&ip, &s1, &s2);
    printf("Loop \tTime(sec) \tChecksum\n");
    
    time_function(&s176, NULL);
    return EXIT_SUCCESS;
}
