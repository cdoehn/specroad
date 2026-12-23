"""Read immutable verification inputs within explicit storage and expansion limits."""
import lzma
import os
import stat


def _identity(info):
    # Reading may update the access time.
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def regular_bytes(path, limit, *, linked="linked_frozen_input", invalid="invalid_frozen_input",
                  oversized="invalid_frozen_input", changed="changed_frozen_input"):
    """Read one single-link regular file and bind its open handle to the checked path."""
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or any(parent.is_symlink() for parent in path.parents):
        raise ValueError(linked)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError(invalid)
    if before.st_size > limit:
        raise ValueError(oversized)

    expected = _identity(before)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if _identity(os.fstat(stream.fileno())) != expected:
            raise ValueError(changed)
        raw = stream.read(before.st_size + 1)
        if (len(raw) != before.st_size or _identity(os.fstat(stream.fileno())) != expected
                or _identity(path.lstat()) != expected):
            raise ValueError(changed)
    return raw


def decode_xz(raw, limit):
    """Bound the decoder dictionary and the single stream output separately."""
    try:
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64 << 20)
        result = decoder.decompress(raw, max_length=limit + 1)
    except lzma.LZMAError as error:
        raise ValueError('invalid_xz_input') from error
    if len(result) > limit or not decoder.eof or decoder.unused_data:
        raise ValueError('oversized_incomplete_or_trailing_xz_input')
    return result
