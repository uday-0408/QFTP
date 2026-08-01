"""
Abstract Transport interface and plugin registry for QR Transfer.

Every transport backend (Live QR, Secure QR, Video, PNG, future Bluetooth,
USB, NFC, etc.) must subclass ``Transport`` and implement four methods.

Plugin registration
    Use the ``@TransportRegistry.register`` class-decorator on your
    ``Transport`` subclass.  The registry auto-discovers all transports
    in the ``app/core/protocol/transports/`` package at startup.

Adding a new transport
    1. Create ``app/core/protocol/transports/my_transport.py``.
    2. Subclass ``Transport``, implement the four abstract methods.
    3. Decorate the class with ``@TransportRegistry.register``.
    4. Done — no other file needs modification.

Example::

    @TransportRegistry.register
    class BluetoothTransport(Transport):
        name = "bluetooth"

        def send_frame(self, data: bytes) -> None: ...
        def receive_frame(self) -> bytes | None: ...
        def is_available(self) -> bool: ...
        def close(self) -> None: ...
"""

from __future__ import annotations

import importlib
import pkgutil
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING


# ---------------------------------------------------------------------------
# Abstract Transport
# ---------------------------------------------------------------------------

class Transport(ABC):
    """
    Abstract base class for all transport backends.

    A transport is responsible only for the raw delivery of byte frames —
    it has no knowledge of packets, CRC, or file structure.  That logic
    lives in the protocol layer.

    Subclass this and decorate with ``@TransportRegistry.register`` to
    add a new transport without touching any existing code.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """
        Unique lowercase identifier for this transport (e.g. ``"live_qr"``).

        Used as the registry key.
        """

    @abstractmethod
    def send_frame(self, data: bytes) -> None:
        """
        Transmit a single frame of raw bytes.

        For QR-based transports, this should encode *data* as a QR code and
        display or write it.  For file-based transports, append to the output.

        Args:
            data: Raw packet bytes to transmit.
        """

    @abstractmethod
    def receive_frame(self) -> bytes | None:
        """
        Receive a single frame of raw bytes.

        Blocking or non-blocking depending on the transport implementation.
        Returns ``None`` if no data is available (non-blocking) or on timeout.

        Returns:
            Raw bytes of a received frame, or ``None``.
        """

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check whether this transport is currently usable.

        For camera-based transports, checks camera connectivity.
        For file-based transports, checks output path writability.

        Returns:
            ``True`` if the transport can be used, ``False`` otherwise.
        """

    def close(self) -> None:
        """
        Release any resources held by this transport.

        Subclasses should override to clean up cameras, file handles, sockets,
        etc.  The default implementation does nothing.
        """


# ---------------------------------------------------------------------------
# Plugin Registry
# ---------------------------------------------------------------------------

class TransportRegistry:
    """
    Plugin registry for transport backends.

    Supports both explicit registration (via decorator) and automatic
    discovery (scanning the ``transports`` sub-package).

    Class attributes:
        _registry: ``{name: Transport subclass}`` mapping.
    """

    _registry: dict[str, type[Transport]] = {}

    # ------------------------------------------------------------------
    @classmethod
    def register(cls, transport_cls: type[Transport]) -> type[Transport]:
        """
        Register a ``Transport`` subclass.

        Can be used as a class decorator::

            @TransportRegistry.register
            class MyTransport(Transport):
                name = "my_transport"
                ...

        Args:
            transport_cls: The ``Transport`` subclass to register.

        Returns:
            *transport_cls* unchanged (allows use as decorator).

        Raises:
            TypeError:  If *transport_cls* does not subclass ``Transport``.
            ValueError: If a transport with the same name is already registered.
        """
        if not (isinstance(transport_cls, type) and issubclass(transport_cls, Transport)):
            raise TypeError(
                f"{transport_cls!r} must be a subclass of Transport"
            )
        # Instantiate temporarily to get the name property value
        # (name is a class-level str attribute, not requiring __init__ args)
        transport_name: str = getattr(transport_cls, "name", None)  # type: ignore[assignment]
        if isinstance(transport_name, property):
            raise TypeError(
                f"{transport_cls.__name__}.name must be a class-level string attribute, "
                "not a property, for registration."
            )
        if transport_name is None:
            raise TypeError(
                f"{transport_cls.__name__} must define a class-level `name` string."
            )
        if transport_name in cls._registry:
            raise ValueError(
                f"Transport '{transport_name}' is already registered "
                f"(by {cls._registry[transport_name].__name__})"
            )
        cls._registry[transport_name] = transport_cls
        return transport_cls

    # ------------------------------------------------------------------
    @classmethod
    def get(cls, name: str) -> type[Transport]:
        """
        Retrieve a registered transport class by name.

        Args:
            name: Transport name (e.g. ``"live_qr"``).

        Returns:
            The transport class.

        Raises:
            KeyError: If no transport with that name is registered.
        """
        if name not in cls._registry:
            available = ", ".join(cls._registry) or "none"
            raise KeyError(
                f"Transport '{name}' is not registered. "
                f"Available transports: {available}"
            )
        return cls._registry[name]

    # ------------------------------------------------------------------
    @classmethod
    def list_available(cls) -> list[str]:
        """
        Return names of all registered transports.

        Returns:
            Sorted list of transport name strings.
        """
        return sorted(cls._registry)

    # ------------------------------------------------------------------
    @classmethod
    def discover(cls, package_path: str = "app.core.protocol.transports") -> None:
        """
        Auto-import all modules in *package_path* to trigger ``@register``.

        Call this once at application startup.  All ``Transport`` subclasses
        decorated with ``@TransportRegistry.register`` in the target package
        will be registered automatically.

        Args:
            package_path: Dotted module path to the transports package.
        """
        try:
            package = importlib.import_module(package_path)
        except ImportError:
            return  # Package doesn't exist yet — graceful degradation

        package_dir = getattr(package, "__path__", [])
        for _finder, module_name, _ispkg in pkgutil.iter_modules(package_dir):
            full_name = f"{package_path}.{module_name}"
            try:
                importlib.import_module(full_name)
            except ImportError:
                pass  # Individual transport module failed — skip it
