from enum import Enum

class VideoUpscalingModelFamily(str, Enum):
    REAL_ESRGAN = "real-esrgan"
    SEEDVR2     = "seedvr2"
