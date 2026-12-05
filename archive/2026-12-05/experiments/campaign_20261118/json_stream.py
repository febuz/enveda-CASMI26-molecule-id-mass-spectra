"""Bounded stdlib reader for a top-level JSON array; offline metadata only."""
import json


def iter_json_array(path, chunk_size=65536):
    decoder = json.JSONDecoder()
    with path.open(encoding='utf-8') as source:
        buffer = ''
        eof = False

        def fill():
            nonlocal buffer, eof
            part = source.read(chunk_size)
            buffer += part
            eof = not part
            if len(buffer) > 8 * 1024 * 1024:
                raise ValueError('One metadata object exceeds the bounded buffer')

        def space():
            nonlocal buffer
            while True:
                buffer = buffer.lstrip()
                if buffer or eof:
                    return
                fill()

        space()
        if not buffer.startswith('['):
            raise ValueError('Expected a top-level JSON array')
        buffer = buffer[1:]
        space()
        if buffer.startswith(']'):
            buffer = buffer[1:]
        else:
            while True:
                while True:
                    try:
                        value, end = decoder.raw_decode(buffer)
                        if end == len(buffer) and not eof:
                            fill()
                            continue
                        tail = buffer[end:].lstrip()
                        if tail and tail[0] not in ',]':
                            # raw_decode may accept the initial part of a
                            # number whose exponent/decimal crosses a chunk.
                            raise json.JSONDecodeError('Value boundary not complete', buffer, end)
                        break
                    except json.JSONDecodeError:
                        if eof:
                            raise
                        fill()
                buffer = buffer[end:]
                yield value
                space()
                if buffer.startswith(']'):
                    buffer = buffer[1:]
                    break
                if not buffer.startswith(','):
                    raise ValueError('Missing JSON array separator')
                buffer = buffer[1:]
                space()
        space()
        if buffer:
            raise ValueError('Trailing JSON array content')
