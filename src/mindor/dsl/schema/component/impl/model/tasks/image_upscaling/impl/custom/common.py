from enum import Enum

class ImageUpscalingModelFamily(str, Enum):
    ESRGAN      = "esrgan"
    REAL_ESRGAN = "real-esrgan"
    LDSR        = "ldsr"
    SWINIR      = "swinir"
    HAT         = "hat"

class SwinIRVariant(str, Enum):
    CLASSICAL_SR   = "classical-sr"
    LIGHTWEIGHT_SR = "lightweight-sr"
    REAL_SR_MEDIUM = "real-sr-medium"
    REAL_SR_LARGE  = "real-sr-large"
    GRAY_DN        = "gray-dn"
    COLOR_DN       = "color-dn"
    JPEG_CAR       = "jpeg-car"
    COLOR_JPEG_CAR = "color-jpeg-car"
