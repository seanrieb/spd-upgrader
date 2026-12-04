"""Minimal native USBTMC transport, one logical message per write."""
import struct
import usb.core
import usb.util
import usb.backend.libusb1

IDS = {(0x0483, 0x7540): "legacy/bootloader", (0xf4ec, 0x1430): "application"}


def backend():
    b = usb.backend.libusb1.get_backend()
    if b is None:
        b = usb.backend.libusb1.get_backend(find_library=lambda _: "/opt/homebrew/lib/libusb-1.0.dylib")
    if b is None:
        raise RuntimeError("libusb not found; install with brew install libusb")
    return b


def discover():
    return [d for d in usb.core.find(find_all=True, backend=backend())
            if (d.idVendor, d.idProduct) in IDS]


def frame(msg, tag, size, flags=0):
    return struct.pack("<BBBBIBBBB", msg, tag, tag ^ 255, 0, size, flags, 0, 0, 0)


class USBTMC:
    def __init__(self, device, timeout=15000):
        self.device = device
        self.timeout = timeout
        self.tag = 0
        cfg = device.get_active_configuration()
        intf = next((i for i in cfg if i.bInterfaceClass == 0xfe and i.bInterfaceSubClass == 3), None)
        if intf is None:
            raise RuntimeError("USBTMC interface not found")
        self.interface = intf.bInterfaceNumber
        self.out_ep = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT and usb.util.endpoint_type(e.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK)
        self.in_ep = usb.util.find_descriptor(intf, custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_IN and usb.util.endpoint_type(e.bmAttributes) == usb.util.ENDPOINT_TYPE_BULK)
        if self.out_ep is None or self.in_ep is None:
            raise RuntimeError("bulk endpoints not found")
        usb.util.claim_interface(device, self.interface)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        try:
            usb.util.release_interface(self.device, self.interface)
        finally:
            usb.util.dispose_resources(self.device)

    def next_tag(self):
        self.tag = self.tag % 255 + 1
        return self.tag

    def send(self, data):
        if self.out_ep.write(data, timeout=self.timeout) != len(data):
            raise IOError("short USB bulk write")

    def write(self, data):
        self.send(frame(1, self.next_tag(), len(data), 1) + data + bytes((-len(data)) % 4))

    def read(self, size=4096):
        tag = self.next_tag()
        self.send(frame(2, tag, size))
        packet_size = self.in_ep.wMaxPacketSize
        capacity = ((size + 15 + packet_size - 1)//packet_size)*packet_size
        data = bytes(self.in_ep.read(capacity, timeout=self.timeout))
        if len(data) < 12:
            raise IOError("short USBTMC response")
        msg, rt, inv, _, length, flags, *_ = struct.unpack_from("<BBBBIBBBB", data)
        if msg != 2 or rt != tag or inv != (tag ^ 255) or length > size or len(data) < 12 + length:
            raise IOError("invalid USBTMC response")
        if not flags & 1:
            raise IOError("multi-message response not supported")
        return data[12:12+length]

    def query(self, data, delay=0.15):
        import time
        self.write(data)
        time.sleep(delay)
        return self.read()
