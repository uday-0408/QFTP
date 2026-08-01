# Contributing to QR Transfer

We welcome pull requests! Please adhere to the following guidelines:

1. **Architecture:** Do not break the strict separation between UI, Workers, Protocol, and Packet layers. The UI must never touch a packet directly.
2. **Tests:** All new code must be accompanied by integration and unit tests. Run `pytest` before submitting a PR. Our pipeline requires 100% test passage.
3. **Type Hinting:** All code must be strictly type-hinted.
4. **Style:** We follow PEP-8 and prefer explicit readability over clever one-liners.

Submit an issue before starting major architectural changes to ensure alignment.
