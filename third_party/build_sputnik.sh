# ---- 环境基础（保持）----
export LD_LIBRARY_PATH=$CONDA_PREFIX/lib:$LD_LIBRARY_PATH
export CPLUS_INCLUDE_PATH=$CONDA_PREFIX/include:$CPLUS_INCLUDE_PATH

# ---- 解决 cmake 库版本冲突问题 ----
# 临时屏蔽 conda 的 libcurl 和 libstdc++，使用系统版本
export LD_LIBRARY_PATH_BACKUP=$LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$(echo $LD_LIBRARY_PATH | sed 's|/home/victor/anaconda3/lib:||g')

# ---- 构建Glog----
cd ${SpInfer_HOME}/third_party/glog && mkdir -p build && cd build
/usr/bin/cmake .. \
  -DBUILD_SHARED_LIBS=ON \
  -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DWITH_GFLAGS=OFF \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=${SpInfer_HOME}/third_party/glog/build/_install
/usr/bin/cmake --build . -j"$(nproc)"
/usr/bin/cmake --install .
echo "Finishing glog build."

# ---- GLOG 路径定义（仅最小修改）----
GlogPath="${SpInfer_HOME}/third_party/glog"
if [ -z "$GlogPath" ]; then
  echo "Defining the GLOG path is necessary, but it has not been defined."
else
  export GLOG_PATH="$GlogPath"
  export GLOG_INSTALL="$GLOG_PATH/build/_install"
  export GLOG_HOME="$GLOG_INSTALL"

  # 只让 build/include 参与编译（携带配置宏）；库优先用 _install/lib
  GLOG_INC="$GLOG_PATH/build/include"
  if [ -f "$GLOG_INSTALL/lib/libglog.so" ]; then
    GLOG_LIB="$GLOG_INSTALL/lib/libglog.so"
  else
    GLOG_LIB="$GLOG_PATH/build/libglog.so"
  fi

  # 不要把 _install/include 注入到 CPLUS_INCLUDE_PATH，以免“抢优先级”
  # export CPLUS_INCLUDE_PATH="$GLOG_INSTALL/include:$CPLUS_INCLUDE_PATH"   # ← 注释掉
  export CPLUS_INCLUDE_PATH="$GLOG_INC:${CPLUS_INCLUDE_PATH:-}"
  export LD_LIBRARY_PATH="$GLOG_INSTALL/lib:$LD_LIBRARY_PATH"
  export LIBRARY_PATH="$GLOG_INSTALL/lib:${LIBRARY_PATH:-}"
fi
echo "Finishing glog path definition."

# sudo mkdir -p /usr/local/_hide_glog
# if [ -d /usr/local/include/glog ]; then
#   sudo mv /usr/local/include/glog /usr/local/_hide_glog/
# fi

# ---- 构建 sputnik（仅最小修改传参）----
cd "${SpInfer_HOME}/third_party/sputnik" && mkdir -p build && cd build

# 关键：临时屏蔽会干扰编译器搜索顺序的 include 环境变量
SAVE_CPATH="${CPATH:-}"; SAVE_CINCLUDE="${C_INCLUDE_PATH:-}"; SAVE_CPLUS="${CPLUS_INCLUDE_PATH:-}"
unset CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH

rm -rf CMakeCache.txt CMakeFiles

cmake .. \
    -DGLOG_INCLUDE_DIR=$GLOG_PATH/build/_install/include \
    -DGLOG_LIBRARY=$GLOG_PATH/build/_install/lib/libglog.so \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TEST=OFF \
    -DBUILD_BENCHMARK=OFF \
    -DCUDA_ARCHS="87" \
    -DCUDA_INCLUDE_DIRS=$GLOG_PATH/build/_install/include

# cmake .. \
#   -DCMAKE_BUILD_TYPE=Release \
#   -DCUDA_ARCHS="87" \
#   -DCMAKE_PREFIX_PATH="$GLOG_HOME" \
#   -DCMAKE_CXX_FLAGS="-DGLOG_USE_GLOG_CONFIG_H -DGLOG_USE_GLOG_EXPORT -I$GLOG_HOME/include" \
#   -DCMAKE_SHARED_LINKER_FLAGS="-L$GLOG_HOME/lib -Wl,-rpath,$GLOG_HOME/lib"
make -j"$(nproc)"
echo "Finishing sputnik build."

# 构建后恢复环境变量（可选）
export CPATH="$SAVE_CPATH"; export C_INCLUDE_PATH="$SAVE_CINCLUDE"; export CPLUS_INCLUDE_PATH="$SAVE_CPLUS"

# 恢复 LD_LIBRARY_PATH
export LD_LIBRARY_PATH="$LD_LIBRARY_PATH_BACKUP"

# # 3) 成功后想还原再改回去
# if [ -d /usr/local/include/glog ]; then
#   sudo mv /usr/local/_hide_glog/glog /usr/local/include/
# fi

# SputnikPath="${SpInfer_HOME}/third_party/sputnik"
# if [ -z "$SputnikPath" ]
# then
#   echo "Defining the Sputnik path is necessary, but it has not been defined."
# else
#   export SPUTNIK_PATH=$SputnikPath
#   export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$SPUTNIK_PATH/build/sputnik
# fi
