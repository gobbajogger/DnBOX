#define main corpus_main
#include ENGINE_DRIVER
#undef main
int main(int argc,char **argv){
    int result=corpus_main(argc,argv);
#if COUNT_HELPERS
    printf("generic helper site totals:");
    for(unsigned i=0;i<7;i++){printf(" %llu",site_counts[i]);if(!site_counts[i])result=12;}
    printf("\n");
#endif
    return result;
}
