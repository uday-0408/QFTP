"""
Adaptive chunk size calculator for QR Transfer.

Answers two questions automatically:
  1. Given a QR version and error-correction level, what is the largest
     DataPacket payload that safely fits inside one QR code?
  2. Given a desired payload size, what is the minimum QR version needed?

The capacity table covers QR versions 1–40 in all four error-correction
levels (L / M / Q / H) for *binary* (byte) mode, which is what QR Transfer
always uses.

Usage::

    calc = AdaptiveChunkCalculator()
    chunk = calc.optimal_chunk(qr_version=10, error_correction="M")
    # → 184  (213 bytes QR capacity - 29 bytes DataPacket header)

    version = calc.minimum_qr_version(chunk_size=500, error_correction="M")
    # → 16
"""


# ---------------------------------------------------------------------------
# QR Version capacity table — binary (byte) mode
# Source: ISO/IEC 18004:2015 Table 7
# Format: { version: { "L": int, "M": int, "Q": int, "H": int } }
# ---------------------------------------------------------------------------

QR_BINARY_CAPACITY: dict[int, dict[str, int]] = {
    1:  {"L": 17,   "M": 14,   "Q": 11,   "H": 7},
    2:  {"L": 32,   "M": 26,   "Q": 20,   "H": 14},
    3:  {"L": 53,   "M": 42,   "Q": 32,   "H": 24},
    4:  {"L": 78,   "M": 62,   "Q": 46,   "H": 34},
    5:  {"L": 106,  "M": 84,   "Q": 60,   "H": 44},
    6:  {"L": 134,  "M": 106,  "Q": 74,   "H": 58},
    7:  {"L": 154,  "M": 122,  "Q": 86,   "H": 64},
    8:  {"L": 192,  "M": 152,  "Q": 108,  "H": 84},
    9:  {"L": 230,  "M": 180,  "Q": 130,  "H": 98},
    10: {"L": 271,  "M": 213,  "Q": 151,  "H": 119},
    11: {"L": 321,  "M": 251,  "Q": 177,  "H": 137},
    12: {"L": 367,  "M": 287,  "Q": 203,  "H": 155},
    13: {"L": 425,  "M": 331,  "Q": 241,  "H": 177},
    14: {"L": 458,  "M": 362,  "Q": 258,  "H": 194},
    15: {"L": 520,  "M": 412,  "Q": 292,  "H": 220},
    16: {"L": 586,  "M": 450,  "Q": 322,  "H": 250},
    17: {"L": 644,  "M": 504,  "Q": 364,  "H": 280},
    18: {"L": 718,  "M": 560,  "Q": 394,  "H": 310},
    19: {"L": 792,  "M": 624,  "Q": 442,  "H": 338},
    20: {"L": 858,  "M": 666,  "Q": 482,  "H": 382},
    21: {"L": 929,  "M": 711,  "Q": 509,  "H": 403},
    22: {"L": 1003, "M": 779,  "Q": 565,  "H": 439},
    23: {"L": 1091, "M": 857,  "Q": 611,  "H": 461},
    24: {"L": 1171, "M": 911,  "Q": 661,  "H": 511},
    25: {"L": 1273, "M": 997,  "Q": 715,  "H": 535},
    26: {"L": 1367, "M": 1059, "Q": 751,  "H": 593},
    27: {"L": 1465, "M": 1125, "Q": 805,  "H": 625},
    28: {"L": 1528, "M": 1190, "Q": 868,  "H": 658},
    29: {"L": 1628, "M": 1264, "Q": 908,  "H": 698},
    30: {"L": 1732, "M": 1370, "Q": 982,  "H": 742},
    31: {"L": 1840, "M": 1452, "Q": 1030, "H": 790},
    32: {"L": 1952, "M": 1538, "Q": 1112, "H": 842},
    33: {"L": 2068, "M": 1628, "Q": 1168, "H": 898},
    34: {"L": 2188, "M": 1722, "Q": 1228, "H": 958},
    35: {"L": 2303, "M": 1809, "Q": 1283, "H": 983},
    36: {"L": 2431, "M": 1911, "Q": 1351, "H": 1051},
    37: {"L": 2563, "M": 2017, "Q": 1423, "H": 1093},
    38: {"L": 2699, "M": 2127, "Q": 1499, "H": 1139},
    39: {"L": 2809, "M": 2203, "Q": 1579, "H": 1219},
    40: {"L": 2953, "M": 2331, "Q": 1663, "H": 1273},
}

# DataPacket header size in bytes (magic + flags + transfer_id + pkt_num + payload_len + crc32)
_DATA_HEADER_SIZE: int = 29


class AdaptiveChunkCalculator:
    """
    Calculate optimal payload sizes based on QR code capacity.

    All calculations are based on the ISO/IEC 18004:2015 binary-mode
    capacity table and the fixed ``DataPacket`` header size.

    The calculator is stateless — every method is a pure function.
    """

    # ------------------------------------------------------------------
    def optimal_chunk(
        self,
        qr_version: int,
        error_correction: str,
        header_size: int = _DATA_HEADER_SIZE,
    ) -> int:
        """
        Return the maximum payload bytes that fit in one DataPacket QR code.

        Args:
            qr_version:       QR version (1–40).
            error_correction: Error-correction level ("L", "M", "Q", or "H").
            header_size:      DataPacket header size in bytes (default 29).

        Returns:
            Maximum usable payload bytes (≥ 1).

        Raises:
            ValueError: If *qr_version* or *error_correction* is invalid.
        """
        ec = error_correction.upper()
        self._validate(qr_version, ec)
        capacity: int = QR_BINARY_CAPACITY[qr_version][ec]
        return max(1, capacity - header_size)

    # ------------------------------------------------------------------
    def minimum_qr_version(
        self,
        chunk_size: int,
        error_correction: str,
        header_size: int = _DATA_HEADER_SIZE,
    ) -> int:
        """
        Return the minimum QR version needed to carry *chunk_size* payload bytes.

        Args:
            chunk_size:       Desired payload bytes per DataPacket.
            error_correction: Error-correction level ("L", "M", "Q", or "H").
            header_size:      DataPacket header size in bytes (default 29).

        Returns:
            Minimum QR version (1–40).

        Raises:
            ValueError: If no version can hold *chunk_size* bytes with given EC.
        """
        ec = error_correction.upper()
        if ec not in ("L", "M", "Q", "H"):
            raise ValueError(f"Invalid error correction level: {ec!r}")

        required: int = chunk_size + header_size
        for version in range(1, 41):
            if QR_BINARY_CAPACITY[version][ec] >= required:
                return version

        max_cap = QR_BINARY_CAPACITY[40][ec] - header_size
        raise ValueError(
            f"chunk_size={chunk_size} B exceeds maximum QR v40/{ec} payload "
            f"capacity of {max_cap} B. Reduce chunk size or use a lower "
            f"error-correction level."
        )

    # ------------------------------------------------------------------
    def capacity_table(
        self,
        error_correction: str,
        header_size: int = _DATA_HEADER_SIZE,
    ) -> dict[int, int]:
        """
        Return the payload capacity for every QR version with *error_correction*.

        Args:
            error_correction: Error-correction level ("L", "M", "Q", or "H").
            header_size:      Header size to subtract (default 29).

        Returns:
            ``{version: payload_bytes}`` for versions 1–40.
        """
        ec = error_correction.upper()
        if ec not in ("L", "M", "Q", "H"):
            raise ValueError(f"Invalid error correction level: {ec!r}")
        return {
            v: max(0, QR_BINARY_CAPACITY[v][ec] - header_size)
            for v in range(1, 41)
        }

    # ------------------------------------------------------------------
    def describe(self, qr_version: int, error_correction: str) -> str:
        """
        Human-readable description of capacity for a given QR config.

        Args:
            qr_version:       QR version (1–40).
            error_correction: Error-correction level.

        Returns:
            Descriptive string, e.g. ``"QR v10/M: 213 B total, 184 B payload"``.
        """
        ec = error_correction.upper()
        self._validate(qr_version, ec)
        capacity = QR_BINARY_CAPACITY[qr_version][ec]
        payload  = max(0, capacity - _DATA_HEADER_SIZE)
        return (
            f"QR v{qr_version}/{ec}: {capacity} B total capacity, "
            f"{payload} B payload ({_DATA_HEADER_SIZE} B header)"
        )

    # ------------------------------------------------------------------
    @staticmethod
    def _validate(version: int, ec: str) -> None:
        """Raise ``ValueError`` if version or EC level is out of range."""
        if version not in range(1, 41):
            raise ValueError(f"QR version must be 1–40, got {version}")
        if ec not in ("L", "M", "Q", "H"):
            raise ValueError(f"Error correction must be L/M/Q/H, got {ec!r}")
