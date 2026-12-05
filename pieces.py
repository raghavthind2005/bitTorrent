import hashlib

class Piece:
    def __init__(self, metadata, path):
        self.file_length = metadata["length"]
        self.piece_length = metadata["piece_length"]
        self.piece_hashes = metadata["pieces"]
        self.path = path
        self.completed = set()

        if self.file_length < 0 or self.piece_length <= 0:
            raise ValueError("Invalid file or piece length")

        # round up to include final piece
        self.piece_num = (self.file_length + self.piece_length - 1) // self.piece_length

        if len(self.piece_hashes) != 20 * self.piece_num:
            raise ValueError("Piece hashes do not match the expected piece num")

    def piece_size(self, index: int):
        if not 0 <= index < self.piece_num:
            raise IndexError("piece index out of range")

        offset = index * self.piece_length
        return min(self.piece_length, self.file_length - offset)

    def store_pieces(self, index: int, data):
        expected_size = self.piece_size(index)
        if index in self.completed:
            return False

        if len(data) != expected_size:
            raise ValueError("Invalid piece size")

        # torrent stores one 20bytes sha1 digest per piece
        start = index * 20
        expected = self.piece_hashes[start : start + 20]
        if hashlib.sha1(data).digest() != expected:
            raise ValueError("Piece hash doesn't match")

        # caller creates the file, write at the offset so pieces can arrive out of order
        with open(self.path, "r+b") as file:
            file.seek(index * self.piece_length)
            if file.write(data) != expected_size:
                raise ValueError("Piece write faield")

        # add a piece only after it is verified and write is successful
        self.completed.add(index)
        return True

    def missing_pieces(self):
        missing = []
        for i in range(self.piece_num):
            if i not in self.completed:
                missing.append(i)

        return missing

    def bitfield(self):
        result = bytearray((self.piece_num + 7) // 8)

        for i in self.completed:
            byte_i = i // 8
            # bit torrent num pieces from the high bit of each byte
            mask = 0x80 >> (i % 8)
            result[byte_i] |= mask

        return bytes(result)

    def read_block(self, index, begin, length):
        size = self.piece_size(index)
        if index not in self.completed:
            raise ValueError("Piece not completed")
        if begin < 0 or length <= 0 or begin + length > size:
            raise ValueError("Piece index out of range")

        with open(self.path, "rb") as file:
            # translate offset inside piece to offset inside the file.
            file.seek(index * self.piece_length + begin)
            data = file.read(length)

        if len(data) != length:
            raise ValueError("Invalid read")

        return data
