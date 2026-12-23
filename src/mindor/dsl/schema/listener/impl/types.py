from enum import Enum

class ListenerType(str, Enum):
    HTTP_CALLBACK = "http-callback"
    HTTP_TRIGGER  = "http-trigger"
    VOIP_TRIGGER  = "voip-trigger"
