# urbanmove-ca2


# UrbanMove Taxi Booking — CA2

This educational prototype demonstrates a taxi booking and fare payment using a Solidity smart contract.

## Tools

- Solidity: smart contract
- Remix IDE: compilation and manual interaction
- Ganache: local test blockchain
- MetaMask: browser wallet connected to Ganache
- Python and Web3.py: automated interaction and tests
- Bash: test execution script

## Scope

Each deployed contract represents one journey.

A passenger deposits a fixed fare; the assigned driver accepts the booking; the passenger confirms completion and releases payment.

The passenger can cancel before the driver accepts.

The prototype uses test accounts and test Ether.

It does not implement GPS, real driver verification, dynamic pricing or dispute resolution.