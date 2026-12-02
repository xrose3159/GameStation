"""Bounded per-episode evidence. No filesystem or private-state model access."""
import copy
from collections import OrderedDict
from .contracts import Frame, fields


class Memory:
    def __init__(self, max_frames=128):
        self.frames = OrderedDict()
        self.records = []
        self.notes = {'guide': '', 'working': ''}
        self.max_frames = max_frames

    def deliver(self, observation):
        record = observation.public()
        self.records.append(record)
        self.records = self.records[-64:]
        for frame in observation.frames:
            self.frames[frame.id] = frame
        while len(self.frames) > self.max_frames: self.frames.popitem(last=False)

    def history(self, limit=10):
        if type(limit) is not int or not 1 <= limit <= 64: raise ValueError('limit must be 1–64')
        return copy.deepcopy(self.records[-limit:])

    def inspect(self, frame_id, region):
        if frame_id not in self.frames: raise ValueError('Frame was not delivered or has expired from memory')
        frame = self.frames[frame_id]
        if not isinstance(region, list) or len(region) != 4 or any(type(x) is not int for x in region):
            raise ValueError('region is [x, y, width, height] in source-image pixels')
        x, y, w, h = region
        if min(x, y) < 0 or min(w, h) <= 0 or x + w > frame.image.width or y + h > frame.image.height:
            raise ValueError('Crop outside source image')
        return Frame(f'{frame.id}:crop:{x},{y},{w},{h}', frame.captured_at,
                     frame.image.crop((x, y, x+w, y+h)), 'crop', (frame.id,), (x, y))

    def write(self, section, text):
        if section not in self.notes or not isinstance(text, str): raise ValueError('Invalid note section/text')
        if len(text) > {'guide': 65536, 'working': 16384}[section]: raise ValueError('Note exceeds section limit')
        self.notes[section] = text
        return {'updated': section, 'characters': len(text)}
