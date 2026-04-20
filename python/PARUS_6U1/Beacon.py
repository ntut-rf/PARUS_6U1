# -*- coding: utf-8 -*-
import math
import struct
import numpy as np
from gnuradio import gr
import pmt
import sys

try:
    import reedsolo
except ImportError:
    print("Warning: Can't find 'reedsolo' module. Please run 'pip install reedsolo'.")
    print("Skipping Reed-Solomon error correction steps.\n")
    reedsolo = None


def crc16(data: bytes) -> int:
    crc = 0xffff
    for byte in data:
        crc ^= (byte << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xffff
            else:
                crc = (crc << 1) & 0xffff
    return crc


class AX25Descrambler:
    def __init__(self, tap_mask: int = 0x21000):
        self.d_taps = []
        temp_mask = tap_mask
        for i in range(32):
            if (temp_mask & 0x01) == 1:
                self.d_taps.append(i)
            temp_mask >>= 1
        self.d_shift_register = 0

    def descramble(self, scrambled: bytes) -> bytes:
        unscrambled = bytearray(len(scrambled))
        for i in range(len(scrambled)):
            for j in range(8):
                scrambled_bit = (scrambled[i] >> j) & 0x01
                self.d_shift_register = (self.d_shift_register << 1) & 0xFFFFFFFF

                unscrambled_bit = scrambled_bit
                for t in self.d_taps:
                    tap_bit = (self.d_shift_register >> t) & 0x01
                    unscrambled_bit ^= tap_bit

                self.d_shift_register |= scrambled_bit

                if unscrambled_bit:
                    unscrambled[i] |= (1 << j)
                else:
                    unscrambled[i] &= ~(1 << j)
        return bytes(unscrambled)


def parse_callsign(contents: bytes, offset: int) -> str:
    callsign = ""
    if offset + 6 <= len(contents):
        for i in range(6):
            callsign += chr(contents[offset + i] >> 1)
    return callsign.rstrip()


def decode_packet(raw_packet: list, index: int, descrambler: AX25Descrambler, out_file=None):
    def out_print(*args, **kwargs):
        print(*args, **kwargs)
        if out_file:
            print(*args, file=out_file, **kwargs)
            out_file.flush()

    if not raw_packet:
        out_print("[Error] Empty packet")
        return

    valid_len = raw_packet[0] + 1
    if valid_len <= 0:
        out_print("[Error] Invalid packet length field")
        return

    if len(raw_packet) > valid_len:
        packet = bytes(raw_packet[:valid_len])
    else:
        packet = bytes(raw_packet)

    if len(packet) < 26:
        out_print(f"[Error] original packet length is too short: {len(packet)}")
        return

    payload = packet[10:-16]
    parity = packet[-16:]

    if len(payload) < 0:
        out_print("[Error] Invalid payload slice")
        return

    d_in = bytearray(255)
    d_in[:len(payload)] = payload
    d_in[239:255] = parity

    decoded_payload = d_in[:len(payload)]
    if reedsolo:
        rs = reedsolo.RSCodec(16)
        try:
            rs_decoded = rs.decode(d_in)[0]
            decoded_payload = rs_decoded[:len(payload)]
        except reedsolo.ReedSolomonError:
            out_print("[Warning] Reed-Solomon decode failed, using raw payload")

    unscrambled = descrambler.descramble(decoded_payload)

    if len(unscrambled) < 2:
        out_print("[Error] Unscrambled payload too short for CRC")
        return

    contents = unscrambled[:-2]
    crc_buf = unscrambled[-2:]

    crc_calc = crc16(contents)
    crc_recv = crc_buf[0] | (crc_buf[1] << 8)

    if crc_calc != crc_recv:
        out_print(f"[Warning] Ignoring CRC error (calculated:0x{crc_calc:x} received:0x{crc_recv:x})")

    if len(contents) < 26:
        out_print(f"[Error] Packet content length is too short: {len(contents)}")
        return

    func_id = contents[4] | (contents[5] << 8)
    off = 9
    contents_padded = contents + b'\x00' * 128

    if func_id == 0:
        out_print("EPS Beacon")

        datetime_val, mode, energy_raw, voltage_raw, current_raw, temp_raw, outputs = \
            struct.unpack_from("<IBIHhiH", contents_padded, off)
        off += 19

        def read_UIP(offset):
            u_raw, i_raw, p_raw = struct.unpack_from("<HhH", contents_padded, offset)
            return u_raw / 1000.0, i_raw, p_raw

        U12V_V, I12V_A, P12V_W = read_UIP(off); off += 6
        U5V1_V, I5V1_A, P5V1_W = read_UIP(off); off += 6
        U5V2_V, I5V2_A, P5V2_W = read_UIP(off); off += 6
        U3V3_1_V, I3V3_1_A, P3V3_1_W = read_UIP(off); off += 6
        U3V3_2_V, I3V3_2_A, P3V3_2_W = read_UIP(off); off += 6

        Sat_mode = struct.unpack_from("<h", contents_padded, off)[0]; off += 2
        repeat_counter = contents_padded[off]; off += 1
        LVLH_MODE = contents_padded[off]; off += 1

        off += 2
        callsign = parse_callsign(contents_padded, off)

        out_print(f"    DATETIME: {datetime_val}")
        out_print(f"    MODE: {mode} | Sat_mode: {Sat_mode} | LVLH: {LVLH_MODE}")
        out_print(f"    Energy: {(energy_raw/1000.0):.6f} Wh | Vol: {(voltage_raw/1000.0)} V | Cur: {current_raw} mA | Temp: {(temp_raw/1000.0)} C")
        out_print(f"    Outputs Mask: {outputs}")
        out_print(f"    12V   : {U12V_V} V / {I12V_A} mA / {P12V_W} mW")
        out_print(f"    5V_1  : {U5V1_V} V / {I5V1_A} mA / {P5V1_W} mW")
        out_print(f"    5V_2  : {U5V2_V} V / {I5V2_A} mA / {P5V2_W} mW")
        out_print(f"    3V3_1 : {U3V3_1_V} V / {I3V3_1_A} mA / {P3V3_1_W} mW")
        out_print(f"    3V3_2 : {U3V3_2_V} V / {I3V3_2_A} mA / {P3V3_2_W} mW")
        out_print(f"    Callsign: {callsign}")
        out_print(f"    Repeat Counter: {repeat_counter}")
    else:
        out_print(f">>> Classification: [ Unknown Beacon ] (Func ID: {func_id})")

    sys.stdout.flush()


class Beacon(gr.basic_block):
    """AX.25 Beacon PDU Decoder Block"""

    def __init__(self, log_filename="beacon_decoded.txt", log_mode='a'):
        gr.basic_block.__init__(
            self,
            name='Beacon',
            in_sig=None,
            out_sig=None
        )

        self.pdu_in_port = pmt.intern("pdu_in")
        self.message_port_register_in(self.pdu_in_port)
        self.set_msg_handler(self.pdu_in_port, self.handle_pdu)

        self.descrambler = AX25Descrambler(0x21000)
        self.packet_count = 0
        self.log_file = None

        if log_mode not in ['a', 'w']:
            raise ValueError("log_mode must be 'a' or 'w'")

        try:
            self.log_file = open(log_filename, log_mode, encoding='utf-8')
            print(f"[Beacon] Logging to: {log_filename} ({log_mode})")
        except Exception as e:
            print(f"[Beacon] Failed to open log file '{log_filename}': {e}")
            self.log_file = None

    def handle_pdu(self, msg):
        try:
            if not pmt.is_pair(msg):
                print("[Beacon] Received non-PDU message")
                return

            payload_pmt = pmt.cdr(msg)

            if pmt.is_u8vector(payload_pmt):
                raw_packet = pmt.u8vector_elements(payload_pmt)
            else:
                raw_packet = pmt.to_python(payload_pmt)

            if raw_packet and len(raw_packet) > 0:
                self.packet_count += 1
                print(f"[Beacon] packet_count = {self.packet_count}, len = {len(raw_packet)}")
                decode_packet(list(raw_packet), self.packet_count, self.descrambler, out_file=self.log_file)
            else:
                print("[Beacon] Empty payload")
        except Exception as e:
            print(f"[Beacon] Exception in handle_pdu: {e}")
            sys.stdout.flush()

    def stop(self):
        if self.log_file and not self.log_file.closed:
            self.log_file.close()
        return True