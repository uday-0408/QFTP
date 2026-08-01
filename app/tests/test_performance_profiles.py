"""Tests for PerformanceProfileManager (app/core/performance_profiles.py)."""

import pytest

from app.core.adaptive_chunk import QR_BINARY_CAPACITY, _DATA_HEADER_SIZE
from app.core.performance_profiles import (
    PROFILES,
    PerformanceProfileManager,
    PerformanceProfile,
    ProfileType,
)


class TestProfiles:
    def test_all_profile_types_present(self):
        for pt in ProfileType:
            assert pt in PROFILES

    def test_chunk_sizes_fit_qr_version(self):
        """Each profile's chunk_size + header must fit in its QR version/EC."""
        manager = PerformanceProfileManager()
        for ptype in (ProfileType.MAX_SPEED, ProfileType.BALANCED, ProfileType.MAX_RELIABILITY):
            profile = manager.get(ptype)
            capacity = QR_BINARY_CAPACITY[profile.qr_version][profile.error_correction]
            assert profile.chunk_size + _DATA_HEADER_SIZE <= capacity, (
                f"Profile {ptype.value}: chunk_size={profile.chunk_size} "
                f"+ header={_DATA_HEADER_SIZE} > capacity={capacity}"
            )

    def test_fps_positive(self):
        for pt in ProfileType:
            assert PROFILES[pt].fps > 0

    def test_duplicate_frames_positive(self):
        for pt in ProfileType:
            assert PROFILES[pt].duplicate_frames >= 1

    def test_compression_methods_valid(self):
        valid = ("none", "zstd", "lz4")
        for pt in ProfileType:
            assert PROFILES[pt].compression in valid

    def test_profiles_are_frozen(self):
        profile = PROFILES[ProfileType.BALANCED]
        with pytest.raises((AttributeError, TypeError)):
            profile.fps = 999  # type: ignore[misc]  # Should fail — frozen dataclass


class TestPerformanceProfileManager:
    def setup_method(self):
        self.manager = PerformanceProfileManager()

    def test_get_returns_profile(self):
        for pt in ProfileType:
            profile = self.manager.get(pt)
            assert isinstance(profile, PerformanceProfile)
            assert profile.name == pt

    def test_all_profiles_excludes_custom(self):
        profiles = self.manager.all_profiles()
        names = [p.name for p in profiles]
        assert ProfileType.CUSTOM not in names
        assert len(profiles) == 3

    def test_detect_max_speed(self):
        profile = PROFILES[ProfileType.MAX_SPEED]
        detected = self.manager.detect_type(
            profile.chunk_size, profile.qr_version, profile.error_correction
        )
        assert detected == ProfileType.MAX_SPEED

    def test_detect_balanced(self):
        profile = PROFILES[ProfileType.BALANCED]
        detected = self.manager.detect_type(
            profile.chunk_size, profile.qr_version, profile.error_correction
        )
        assert detected == ProfileType.BALANCED

    def test_detect_custom_on_mismatch(self):
        detected = self.manager.detect_type(
            chunk_size=9999, qr_version=40, ec="L"
        )
        assert detected == ProfileType.CUSTOM

    def test_update_custom(self):
        updated = self.manager.update_custom(
            chunk_size=100,
            qr_version=5,
            error_correction="Q",
            fps=25,
            duplicate_frames=3,
            compression="lz4",
        )
        assert updated.chunk_size       == 100
        assert updated.qr_version       == 5
        assert updated.error_correction == "Q"
        assert updated.fps              == 25
        assert updated.name             == ProfileType.CUSTOM


class TestMaxSpeedProfile:
    def test_uses_l_error_correction(self):
        assert PROFILES[ProfileType.MAX_SPEED].error_correction == "L"

    def test_highest_fps(self):
        speeds = [PROFILES[pt].fps for pt in (
            ProfileType.MAX_SPEED, ProfileType.BALANCED, ProfileType.MAX_RELIABILITY
        )]
        assert PROFILES[ProfileType.MAX_SPEED].fps == max(speeds)

    def test_fewest_duplicate_frames(self):
        dups = {pt: PROFILES[pt].duplicate_frames for pt in (
            ProfileType.MAX_SPEED, ProfileType.BALANCED, ProfileType.MAX_RELIABILITY
        )}
        assert dups[ProfileType.MAX_SPEED] <= min(dups.values())


class TestMaxReliabilityProfile:
    def test_uses_h_error_correction(self):
        assert PROFILES[ProfileType.MAX_RELIABILITY].error_correction == "H"

    def test_most_duplicate_frames(self):
        dups = {pt: PROFILES[pt].duplicate_frames for pt in (
            ProfileType.MAX_SPEED, ProfileType.BALANCED, ProfileType.MAX_RELIABILITY
        )}
        assert dups[ProfileType.MAX_RELIABILITY] >= max(dups.values())
