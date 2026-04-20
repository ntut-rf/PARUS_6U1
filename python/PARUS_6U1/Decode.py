from gnuradio import gr
import pmt

class Decode(gr.basic_block):
    '''PARUS-6U1 ： Decode mode,Find the packet header 0x84 0x9C, and forward the packet to next block.'''
    
    def __init__(self):  
        """"""
        gr.basic_block.__init__(
            self,
            name='PARUS_6U1 Decode',   
            in_sig=None,
            out_sig=None
        )

        self.pdu_in_port = pmt.intern("pdu_in")
        self.pdu_out_port = pmt.intern("pdu_out")

        self.message_port_register_in(self.pdu_in_port)
        self.message_port_register_out(self.pdu_out_port)

        self.set_msg_handler(self.pdu_in_port, self.handle_msg)
        
        
        self.hit_84_9c = []

    def handle_msg(self, msg):
        if not pmt.is_pair(msg):
            print("[PDU] Received non-PDU message")
            return

        data = pmt.cdr(msg)

        if not pmt.is_u8vector(data):
            return

        payload = bytes(pmt.u8vector_elements(data))

        packet_hits = [
            i for i in range(len(payload) - 1)
            if payload[i] == 0x84 and payload[i + 1] == 0x9C
        ]
        self.hit_84_9c.extend(packet_hits)

        if not packet_hits:
            return

        print("[PDU] packet_hits:", packet_hits)
        print("[PDU] forward:", " ".join(f"{b:02x}" for b in payload))
        self.message_port_pub(self.pdu_out_port, msg)

        return