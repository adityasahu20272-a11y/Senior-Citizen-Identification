import cv2
from PIL import Image
from transformers import pipeline


MODEL_NAME = "wkcn/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M"

AGE_PROMPTS = {
    "a photo of a child or teenager under 18 years old": 14,
    "a photo of a young adult in their 20s": 25,
    "a photo of an adult in their 30s": 35,
    "a photo of a middle-aged adult in their 40s": 45,
    "a photo of a mature adult in their 50s": 55,
    "a photo of an elderly senior citizen in their 60s": 65,
    "a photo of a very old elderly senior citizen over 70 years old": 76,
}

GENDER_PROMPTS = {
    "a photo of a male man or boy": "Male",
    "a photo of a female woman or girl": "Female",
}


class SeniorCitizenAnalyzer:
    def __init__(self):
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        self._clip = None

    def load_model(self):
        if self._clip is None:
            self._clip = pipeline(
                "zero-shot-image-classification",
                model=MODEL_NAME,
                device=-1,
            )

    def detect_faces(self, frame_bgr):
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        rects = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=9,
            minSize=(95, 95),
        )
        return [tuple(map(int, r)) for r in rects]

    def classify_face(self, frame_bgr, rect):
        self.load_model()
        h_img, w_img = frame_bgr.shape[:2]
        x, y, w, h = rect

        pad_x = int(w * 0.25)
        pad_top = int(h * 0.30)
        pad_bot = int(h * 0.25)

        x1 = max(0, x - pad_x)
        y1 = max(0, y - pad_top)
        x2 = min(w_img, x + w + pad_x)
        y2 = min(h_img, y + h + pad_bot)

        crop_bgr = frame_bgr[y1:y2, x1:x2]
        if crop_bgr.size == 0:
            return 30, "Male"

        crop_rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(crop_rgb)

        age_res = self._clip(pil_img, candidate_labels=list(AGE_PROMPTS.keys()))
        top1, top2 = age_res[0], age_res[1]
        s1, s2 = float(top1["score"]), float(top2["score"])
        est_age = int(
            round(
                (AGE_PROMPTS[top1["label"]] * s1 + AGE_PROMPTS[top2["label"]] * s2)
                / max(s1 + s2, 1e-6)
            )
        )
        est_age = max(5, min(90, est_age))

        gender_res = self._clip(pil_img, candidate_labels=list(GENDER_PROMPTS.keys()))
        gender = GENDER_PROMPTS[gender_res[0]["label"]]

        return est_age, gender
