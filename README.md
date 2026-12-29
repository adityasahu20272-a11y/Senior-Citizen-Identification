<div align="center">

# Senior Citizen Identification & Visitor Logger

**Multi-Person Real-Time Age, Gender & Senior Citizen Tracking Desktop App**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x%20Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-Deep%20Learning-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Hugging Face](https://img.shields.io/badge/TinyCLIP-Transformers-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)](https://huggingface.co/wkcn/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M)
[![Pandas](https://img.shields.io/badge/Pandas-CSV%20%26%20Excel%20Logs-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Tkinter](https://img.shields.io/badge/Tkinter-Desktop%20GUI-2B2B2B?style=for-the-badge)](https://docs.python.org/3/library/tkinter.html)

*A real-time computer vision desktop application that detects multiple people from a webcam or video feed, tracks each visitor with persistent IDs, estimates age and gender, flags anyone aged over 60 as a Senior Citizen, and logs each visit automatically to CSV and Excel.*

</div>

---

## Conditional Identification & Logging Logic

| Input Source | Predicted Age | Senior Citizen Flag | Logged Output (CSV & Excel) |
| :---: | :---: | :---: | :--- |
| **Webcam / Video** | **60 or below** | **No** | Person ID, Age, Gender, No, Visit Time, Source |
| **Webcam / Video** | **Above 60** | **Yes (Senior Citizen)** | Person ID, Age, Gender, Yes, Visit Time, Source |

---

## Tech Stack, Libraries & Software

| Category | Technology / Library | Purpose in This Project |
| :--- | :--- | :--- |
| **Language** | **Python 3.10+** | Core application, tracking, and logging pipeline |
| **Computer Vision** | **OpenCV (opencv-python<5)** | Webcam/video capture, Haar Cascade multi-face detection, and live bounding-box overlays |
| **Zero-Shot ML** | **PyTorch + Transformers (TinyCLIP)** | Age-bracket and gender estimation via wkcn/TinyCLIP-ViT-8M-16-Text-3M-YFCC15M |
| **Object Tracking** | **CentroidTracker (NumPy)** | Euclidean-distance centroid matching to help log each person once per visit |
| **Data Logging** | **Pandas + OpenPyXL** | Thread-safe append logging to logs/visitors_log.csv and logs/visitors_log.xlsx |
| **Image Handling** | **Pillow (PIL)** | Face-crop conversion for TinyCLIP inference and live Tkinter frame rendering |
| **Desktop GUI** | **Tkinter + ttk.Treeview** | Dark-themed UI with KPI counters, live feed panel, and highlighted senior rows |
| **Concurrency** | **threading + queue** | Keeps video streaming and model inference off the main GUI thread |

---

## End-to-End Pipeline

    [ Live Webcam or Uploaded Video (.mp4 / .mov / .avi / .mkv / .m4v) ]
                                    |
                                    v
    +------------------------------------------------------------------+
    |              1. Multi-Face Detection (OpenCV)                    |
    |  - Convert frame to grayscale                                    |
    |  - Haar Cascade returns bounding boxes for every visible face    |
    +-------------------------------+----------------------------------+
                                    v
    +------------------------------------------------------------------+
    |           2. Persistent ID Tracking (CentroidTracker)            |
    |  - Assigns a stable track ID across consecutive frames           |
    |  - Helps avoid logging the same visitor on every frame           |
    +-------------------------------+----------------------------------+
                                    v
    +------------------------------------------------------------------+
    |       3. Zero-Shot Age & Gender Inference (TinyCLIP)             |
    |  - Crops padded face region and runs 5-frame confirmation        |
    |  - Computes weighted age estimate and majority gender vote       |
    +-------------------------------+----------------------------------+
                                    v
    +------------------------------------------------------------------+
    |               4. Senior Citizen Flag & Logging                   |
    |  - Age > 60  -> Flag as Senior Citizen (orange-red highlight)    |
    |  - Age <= 60 -> Standard Adult (green bounding box)              |
    |  - Save visit record to CSV & Excel (.xlsx)                      |
    +------------------------------------------------------------------+

---

## Project Structure

    Senior-Citizen-Identification/
    |-- app.py                     # Application entry point
    |-- detection/
    |   |-- __init__.py
    |   |-- analyzer.py            # OpenCV face detection + TinyCLIP age/gender inference
    |   |-- tracker.py             # CentroidTracker for unique visitor ID assignment
    |   +-- logger.py              # Thread-safe CSV & Excel (.xlsx) visitor logger
    |-- gui/
    |   |-- __init__.py
    |   +-- interface.py           # Dark-themed Tkinter GUI, KPI cards & Treeview table
    |-- requirements.txt           # Python dependencies (opencv-python<5 pinned)
    +-- README.md                  # Project documentation

---

## Quick Start

    git clone https://github.com/adityasahu20272-a11y/Senior-Citizen-Identification.git
    cd Senior-Citizen-Identification
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    python app.py

---

## Usage Notes

* Click **Start Webcam** or **Upload Video** to run multi-person detection and tracking.
* On the first launch, the TinyCLIP model downloads automatically from Hugging Face if not already cached.
* Detected visitors are saved to **logs/visitors_log.csv** and **logs/visitors_log.xlsx** (accessible via **Open Logs Folder**).
* Better front lighting and keeping faces clearly visible generally improve tracking stability and age/gender consistency.

---

<div align="center">

Built by **[Aditya Narayan Sahu](https://github.com/adityasahu20272-a11y)**

</div>
