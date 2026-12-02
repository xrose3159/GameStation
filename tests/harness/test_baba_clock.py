"""The native SDL clock must apply each inference pause exactly once."""
from pathlib import Path
import subprocess


def test_sdl_gettimeofday_clock_is_not_adjusted_twice(tmp_path):
    source=Path(__file__).resolve().parents[2]/'integrations/native_baba/clock.c'
    test=tmp_path/'check.c'
    test.write_text('#include "'+str(source)+'"\n'+r'''
#include <assert.h>
static uint32_t fake_ticks(){struct timeval t;gettimeofday(&t,0);return (uint64_t)t.tv_sec*1000+t.tv_usec/1000;}
static uint64_t fake_counter(){struct timeval t;gettimeofday(&t,0);return (uint64_t)t.tv_sec*1000000+t.tv_usec;}
static uint64_t fake_frequency(){return 1000000;}
static void* auxiliary(void* arg){
 uint64_t expected=fake_counter(),actual=counter();
 assert(actual>=expected && actual-expected<1000000);return 0;
}
int main(){
 main_thread=pthread_self();active=1;real_ticks=fake_ticks;real_counter=fake_counter;frequency=fake_frequency;
 uint32_t t=get_ticks();uint64_t c=counter();paused_ns=60000000000ULL;
 uint32_t delta=t-get_ticks();uint64_t cd=c-counter();
 assert(delta>59000 && delta<=60000);assert(cd>59000000 && cd<=60000000);
 pthread_t worker;assert(pthread_create(&worker,0,auxiliary,0)==0);pthread_join(worker,0);
 return 0;
}
''')
    binary=tmp_path/'check'
    subprocess.run(['gcc','-O2',str(test),'-o',str(binary),'-ldl','-pthread'],check=True,capture_output=True)
    subprocess.run([str(binary)],check=True,capture_output=True)
