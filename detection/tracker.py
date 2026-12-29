from collections import OrderedDict
import numpy as np


class CentroidTracker:
    """Assigns persistent integer IDs to detected faces across video frames."""

    def __init__(self, max_disappeared=25, max_distance=95):
        self.next_id = 1
        self.objects = OrderedDict()
        self.disappeared = OrderedDict()
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance

    def register(self, centroid):
        oid = self.next_id
        self.objects[oid] = centroid
        self.disappeared[oid] = 0
        self.next_id += 1
        return oid

    def deregister(self, oid):
        del self.objects[oid]
        del self.disappeared[oid]

    def update(self, rects):
        """Returns list of (track_id, (x, y, w, h)) active in the current frame."""
        if len(rects) == 0:
            for oid in list(self.disappeared.keys()):
                self.disappeared[oid] += 1
                if self.disappeared[oid] > self.max_disappeared:
                    self.deregister(oid)
            return []

        input_centroids = np.array(
            [(int(x + w / 2), int(y + h / 2)) for (x, y, w, h) in rects],
            dtype=np.float32,
        )

        active = []
        if len(self.objects) == 0:
            for i, rect in enumerate(rects):
                oid = self.register(input_centroids[i])
                active.append((oid, rect))
            return active

        object_ids = list(self.objects.keys())
        object_centroids = np.array(list(self.objects.values()), dtype=np.float32)

        dist = np.linalg.norm(
            object_centroids[:, None, :] - input_centroids[None, :, :], axis=2
        )

        rows = dist.min(axis=1).argsort()
        cols = dist.argmin(axis=1)[rows]

        used_rows = set()
        used_cols = set()

        for row, col in zip(rows, cols):
            if row in used_rows or col in used_cols:
                continue
            if dist[row, col] > self.max_distance:
                continue
            oid = object_ids[row]
            self.objects[oid] = input_centroids[col]
            self.disappeared[oid] = 0
            active.append((oid, rects[col]))
            used_rows.add(row)
            used_cols.add(col)

        for row in set(range(dist.shape[0])) - used_rows:
            oid = object_ids[row]
            self.disappeared[oid] += 1
            if self.disappeared[oid] > self.max_disappeared:
                self.deregister(oid)

        for col in set(range(dist.shape[1])) - used_cols:
            oid = self.register(input_centroids[col])
            active.append((oid, rects[col]))

        return active
