"""Render Seniora's original book exchange BGM as a looping Ogg Vorbis file."""

import argparse
import struct
from pathlib import Path

import numpy as np
import soundfile as sf


RATE = 44100
BEAT = 60 / 76
OUTPUT = Path(__file__).resolve().parents[2] / "game/audio/music/book_exchange.ogg"

# Bass and upper voicing, one bar per row.
CHORDS = (
    (41, 57, 60, 64, 67), (40, 55, 60, 62, 67),
    (38, 57, 60, 64, 65), (36, 55, 57, 64, 67),
    (46, 57, 60, 62, 65), (45, 53, 57, 60, 67),
    (43, 53, 57, 58, 62), (36, 55, 58, 62, 65),
    (41, 57, 60, 64, 67), (40, 55, 60, 62, 67),
    (38, 57, 60, 64, 69), (37, 53, 58, 62, 68),
    (46, 57, 60, 62, 65), (45, 53, 57, 60, 64),
    (43, 53, 57, 58, 62), (36, 55, 58, 62, 65),
)
# Each tuple gives beat within the bar and MIDI pitch. Empty bars leave room for dialogue.
MELODY = (
    ((0.5, 72), (1.5, 69), (3, 67)), ((1, 64), (2.75, 67)),
    ((0.75, 69), (2, 74), (3.2, 72)), (),
    ((0.5, 69), (1.6, 65), (3, 62)), ((0.75, 60), (2.5, 65)),
    ((1, 67), (2.4, 69)), ((0.8, 67),),
    ((0.5, 72), (1.6, 69), (2.8, 76)), ((0.5, 74), (2, 72)),
    ((0.7, 69), (1.75, 76), (3, 77)), ((0.85, 76), (2.6, 74)),
    ((0.5, 72), (2, 69), (3, 65)), ((1, 64),),
    ((0.5, 65), (1.8, 69), (3, 67)), ((0.8, 62),),
)


def frequency(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def keys(midi, sustain):
    t = np.arange(round(RATE * (sustain + 0.65))) / RATE
    phase = 2 * np.pi * frequency(midi) * t
    attack = 1 - np.exp(-t / 0.008)
    release = np.exp(-np.maximum(0, t - sustain) / 0.16)
    fundamental = (np.sin(phase) + 0.21 * np.sin(phase * 1.0023)) * np.exp(-1.3 * t)
    overtones = (
        0.23 * np.sin(phase * 2.003) * np.exp(-3.1 * t)
        + 0.11 * np.sin(phase * 3.012) * np.exp(-5.6 * t)
        + 0.05 * np.sin(phase * 4.024) * np.exp(-11 * t)
    )
    return (fundamental + overtones) * attack * release


def pad(midi, length):
    t = np.arange(round(RATE * length)) / RATE
    phase = 2 * np.pi * frequency(midi) * t
    envelope = np.sin(np.pi * t / length) ** 1.5
    return (np.sin(phase) + 0.28 * np.sin(phase * 1.004) + 0.1 * np.sin(phase * 2)) * envelope


def add(track, time, signal, gain, pan=0.0):
    # Notes and room reflections can ring across the loop point.
    offset = (round(time * RATE) + np.arange(len(signal))) % len(track)
    balance = np.pi * (pan + 1) / 4
    track[offset] += (signal * gain)[:, None] * np.array([np.cos(balance), np.sin(balance)])


def arrangement():
    """Yield part, onset beat, note, duration in beats, gain, and pan."""
    for bar, (bass, lower, middle, upper, top) in enumerate(CHORDS):
        start = bar * 4
        yield "keys", start, bass, 2.25 / BEAT, 0.13, -0.22
        for beat, note in ((0.2, lower), (0.82, middle), (1.67, top), (2.53, upper), (3.26, middle)):
            yield "keys", start + beat, note, 1.05 / BEAT, 0.043 if beat > 2 else 0.055, -0.13
        for note, pan in ((lower, -0.40), (upper, 0.38)):
            yield "pad", start - 0.18 / BEAT, note, 4 + 0.5 / BEAT, 0.030, pan
        for beat, note in MELODY[bar]:
            yield "melody", start + beat, note, 0.83 / BEAT, 0.096, 0.25


def render():
    dry = np.zeros((round(4 * len(CHORDS) * BEAT * RATE), 2), dtype=np.float32)
    for part, beat, note, duration, gain, pan in arrangement():
        sound = pad(note, duration * BEAT) if part == "pad" else keys(note, duration * BEAT)
        add(dry, beat * BEAT, sound, gain, pan)

    room = dry.copy()
    for delay, gain in ((0.043, 0.12), (0.087, 0.085), (0.16, 0.055), (0.257, 0.028)):
        room += gain * np.roll(dry[:, ::-1], round(delay * RATE), axis=0)
    return room * (0.66 / np.max(np.abs(room)))


def midi_delta(ticks):
    encoded = [ticks & 127]
    while ticks >= 128:
        ticks >>= 7
        encoded.append(128 | (ticks & 127))
    return bytes(reversed(encoded))


def midi_track(events, end_tick):
    data = bytearray()
    previous = 0
    for tick, event in sorted(events, key=lambda item: item[0]):
        data.extend(midi_delta(tick - previous) + event)
        previous = tick
    data.extend(midi_delta(end_tick - previous) + b"\xff\x2f\x00")
    return b"MTrk" + struct.pack(">I", len(data)) + data


def write_midi(path):
    beat_ticks = 480
    end_tick = beat_ticks * 4 * len(CHORDS)
    tempo = round(BEAT * 1_000_000)
    conductor = midi_track([(0, b"\xff\x51\x03" + tempo.to_bytes(3, "big"))], end_tick)
    tracks = [conductor]
    for part, channel, program, label in (
        ("keys", 0, 0, b"Book Exchange - Piano Accompaniment"),
        ("melody", 1, 0, b"Book Exchange - Piano Melody"),
        ("pad", 2, 89, b"Book Exchange - Warm Pad"),
    ):
        events = [(0, b"\xff\x03" + bytes([len(label)]) + label), (0, bytes([0xC0 | channel, program]))]
        for instrument, beat, note, duration, gain, _ in arrangement():
            if instrument != part:
                continue
            onset = max(0, round(beat * beat_ticks))
            release = min(end_tick, round((beat + duration) * beat_ticks))
            # Shorten held pad notes before the next bar can retrigger the same key.
            if part == "pad":
                release = min(release, round((beat + 4) * beat_ticks) - 1)
            velocity = round(28 + 320 * gain)
            events.append((onset, bytes([0x90 | channel, note, velocity])))
            events.append((release, bytes([0x80 | channel, note, 0])))
        tracks.append(midi_track(events, end_tick))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), beat_ticks) + b"".join(tracks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--midi", type=Path, help="Also export the score as editable MIDI.")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    track = render()
    pending = args.output.with_suffix(".tmp")
    with sf.SoundFile(pending, "w", RATE, 2, format="OGG", subtype="VORBIS") as output:
        for start in range(0, len(track), RATE):
            output.write(track[start:start + RATE])
    pending.replace(args.output)
    print(args.output)
    if args.midi:
        write_midi(args.midi)
        print(args.midi)


if __name__ == "__main__":
    main()
