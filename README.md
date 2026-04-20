

## Build and  Installation
```bash
sudo apt install cmake -y
pip install reedsolo numpy 
```

## 1. Creater build and in to 
```bash
cd ~/gr-PARUS_6U1
mkdir -p build
cd build
```

## 2. Configure CMake to lock the GNU Radio system path and avoid missing YAML files
```bash
cmake -DCMAKE_INSTALL_PREFIX=$(gnuradio-config-info --prefix) ..
```
## 3. Compilation and Installation
```bash
make -j4
sudo make install
sudo ldconfig
```

