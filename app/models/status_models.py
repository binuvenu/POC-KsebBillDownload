from enum import Enum


class RowStatus(str, Enum):
    SUCCESS = "Success"
    FAILED = "Failed"
    INVALID = "Invalid"
    PROCESSING = "Processing"
    PENDING = "Pending"
