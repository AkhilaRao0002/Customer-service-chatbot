import hashlib


def calculate_file_hash(file_path: str) -> str:
    # SHA stands for Secure Hash Algorithm, and 256 refers to the 256-bit output it produces.
    # The result is always 256 bits, represented as 64 hexadecimal characters, regardless of whether the input is a tiny text file or a large PDF.
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file: # rb = readbinary

        while chunk := file.read(4096):# read in chunks of 4096 bites
            sha256.update(chunk) # update into sha calculator

    return sha256.hexdigest()


def calculate_upload_hash(file) -> str:
    sha256 = hashlib.sha256()

    while chunk := file.read(4096):
        sha256.update(chunk)

    file.seek(0)

    return sha256.hexdigest()