"""Read a HOI4 minidump: which engine classes, countries and AIs were on the crashing stack.

python agent_tools/crash_dump.py [CRASH_FOLDER_NAME] [--game PATH]

Defaults to the newest folder in ../../crashes. Read only. Needs pefile, and the
hoi4.exe that wrote the dump (it warns when the game was updated since).
The country offsets were read from version 1.20.2.1 and may move with an update.
"""
import argparse
import struct
from pathlib import Path

import pefile

CRASHES = Path(__file__).resolve().parents[3] / 'crashes'
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Hearts of Iron IV')
REGISTERS = 'rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15 rip'.split()
STACK_BYTES = 0x2000
COUNTRY_INDEX, COUNTRY_ADJECTIVE, AI_COUNTRY = 0x8, 0x30, 0x8


class Dump:
    def __init__(self, path, exe):
        self.data = path.read_bytes()
        count, table = struct.unpack_from('<II', self.data, 8)
        streams = {}
        for i in range(count):
            kind, _, offset = struct.unpack_from('<III', self.data, table + 12 * i)
            streams[kind] = offset
        self.regions = []
        if 5 in streams:
            for i in range(struct.unpack_from('<I', self.data, streams[5])[0]):
                self.regions.append(struct.unpack_from('<QII', self.data, streams[5] + 4 + 16 * i))
        for i in range(struct.unpack_from('<I', self.data, streams[4])[0]):
            base, size, _, _, name = struct.unpack_from('<QIIII', self.data, streams[4] + 4 + 108 * i)
            length = struct.unpack_from('<I', self.data, name)[0]
            if self.data[name + 4:name + 4 + length].decode('utf-16le').lower().endswith('hoi4.exe'):
                self.base, self.size = base, size
        pe = pefile.PE(str(exe), fast_load=True)
        self.image = pe.get_memory_mapped_image()
        self.preferred = pe.OPTIONAL_HEADER.ImageBase
        self.same_build = pe.OPTIONAL_HEADER.SizeOfImage == self.size
        record = streams[6] + 8
        self.code, _, _, self.address = struct.unpack_from('<IIQQ', self.data, record)
        context = struct.unpack_from('<I', self.data, streams[6] + 164)[0]
        self.registers = dict(zip(REGISTERS, struct.unpack_from('<17Q', self.data, context + 0x78)))

    def read(self, address, size):
        for start, length, offset in self.regions:
            if start <= address and address + size <= start + length:
                return self.data[offset + address - start:offset + address - start + size]
        return None

    def pointer(self, address):
        raw = self.read(address, 8)
        return struct.unpack('<Q', raw)[0] if raw else None

    def class_of_table(self, address):
        """Class name when the address is a virtual function table (MSVC RTTI)."""
        rva = address - self.base
        if not 8 <= rva < len(self.image) - 8:
            return None
        locator = struct.unpack_from('<Q', self.image, rva - 8)[0] - self.preferred
        if not 0 < locator < len(self.image) - 24:
            return None
        signature, _, _, descriptor, _, itself = struct.unpack_from('<6I', self.image, locator)
        if signature != 1 or itself != locator or descriptor + 24 > len(self.image):
            return None
        end = self.image.find(b'\0', descriptor + 16)
        name = self.image[descriptor + 16:end].decode('latin1')
        return name[4:].removesuffix('@@') if name.startswith('.?A') else name

    def text(self, address):
        """A std::string stored at the address, when its characters were captured."""
        raw = self.read(address, 32)
        if not raw:
            return ''
        length, capacity = struct.unpack_from('<QQ', raw, 16)
        if capacity == 15:
            return raw[:min(length, 15)].decode('utf-8', 'replace')
        content = self.read(struct.unpack_from('<Q', raw)[0], length) if length < 200 else None
        return content.decode('utf-8', 'replace') if content else '(not captured)'

    def describe(self, address):
        table = self.pointer(address)
        name = self.class_of_table(table) if table else None
        if name == 'CCountry':
            index = struct.unpack('<i', self.read(address + COUNTRY_INDEX, 4))[0]
            return f'CCountry index {index} "{self.text(address + COUNTRY_ADJECTIVE)}"'
        if name == 'CCountryAI':
            country = self.pointer(address + AI_COUNTRY)
            if country == 0:
                return 'CCountryAI NEVER INITIALISED (no country)'
            return f'CCountryAI of {self.describe(country) if country else "?"}'
        return name or ''


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder', nargs='?')
    parser.add_argument('--game', type=Path, default=GAME)
    args = parser.parse_args()
    folder = CRASHES / args.folder if args.folder else max(CRASHES.glob('hoi4_*'))
    dump = Dump(folder / 'minidump.dmp', args.game / 'hoi4.exe')
    print(folder.name)
    if not dump.same_build:
        print('WARNING: hoi4.exe is not the build that crashed, class names are unreliable')
    print(f'exception {dump.code:#x} at hoi4+{dump.address - dump.base:x}')
    for name, value in dump.registers.items():
        found = dump.describe(value)
        if found:
            print(f'  {name}: {found}')
    print('stack, innermost first:')
    previous = None
    for offset in range(0, STACK_BYTES, 8):
        value = dump.pointer(dump.registers['rsp'] + offset)
        if value is None:
            break
        found = dump.describe(value)
        if found and found != previous:
            print(f'  +{offset:04x} {found}')
            previous = found


if __name__ == '__main__':
    main()
