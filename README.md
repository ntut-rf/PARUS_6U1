# gr-PARUS_6U1

This is a GNU Radio Out-Of-Tree (OOT) module for the PARUS-6U1 satellite.

## Features
* **Decode Block**: Scan PDU packets header `0x84 0x9C`  and forwarding。
* **Beacon Block**: downlink EPS decoder for PARUS_6U1：
  * Reed-Solomon Error Correction (RS)
  * AX.25 G3RUH Descrambling
  * CRC16 Verification
  * EPS Telemetry Parsing (Voltage, Current, Power for 12V/5V/3.3V lines, Sat Mode, LVLH)

## Dependencies
* GNU Radio 3.10+
* Python 3
* `reedsolo`

## Usage
To use in conjunction with gr-satellites: Connect the output of the Sync to PDU block to PARUS_6U1_Decode, and then chain it to PARUS_6U1_Beacon to view real-time.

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

