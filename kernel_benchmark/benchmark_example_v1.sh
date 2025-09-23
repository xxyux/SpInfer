# Copyright 2023 The FLash-LLM Authors. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
# http://www.apache.org/licenses/LICENSE-2.0
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

#flash-llm v1指的是不加数据重排，v2指的是加数据重排。
#在flash-llm v1的时候运行ncu会出现Analysis_launch_phase_overhead_incl,这会对性能造成影响
#所以分了两个脚本解决这个问题。


M=(8192)
K=(29568)
N=(8 16 32)
SPLIT_K=(7)
SPARSITY=(40 50 60 70)


for ((i=0; i<${#M[@]}; i++)); do
    m=${M[i]}
    k=${K[i]}
    sk=${SPLIT_K[i]}
    for n in "${N[@]}"; do
        for s in "${SPARSITY[@]}"; do
            echo "Running spinfer and cublas test case: M=$m, K=$k, N=$n, S=$s, SK=$sk"
            sudo HOME=/home/victor /usr/local/cuda-12.6/bin/ncu -f -k "SpMM_Kernel_bitmap_v3" -s 100 -c 20 --set full -o ncu-result/spmm_test_BS${n}_SP${s} ./spmm_test $m $k $n $s $sk
        done
    done
done



# ./spmm_test 21504 7168 32 70 5