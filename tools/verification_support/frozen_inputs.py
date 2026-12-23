"""Bound one complete frozen XZ stream."""
import lzma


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
