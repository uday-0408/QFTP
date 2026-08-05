"""
Transport plugin stubs for QR Transfer.

Each module in this package registers itself with ``TransportRegistry``
using the ``@TransportRegistry.register`` decorator.

Actual implementations are added in later phases.  The stubs define the
structure so ``TransportRegistry.discover()`` works from Phase 2 onwards.
"""
