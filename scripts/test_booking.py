import json
from pathlib import Path

from web3 import Web3


ROOT = Path(__file__).resolve().parents[1]

config = json.loads(
    (ROOT / "config.json").read_text(encoding="utf-8-sig")
)

abi = json.loads(
    (ROOT / "build" / "abi.json").read_text(
        encoding="utf-8-sig"
    )
)

bytecode = (
    ROOT / "build" / "bytecode.txt"
).read_text(encoding="utf-8-sig").strip()

if not bytecode.startswith("0x"):
    bytecode = "0x" + bytecode

w3 = Web3(
    Web3.HTTPProvider(
        config["rpc_url"],
        request_kwargs={"timeout": 30}
    )
)

if not w3.is_connected():
    raise SystemExit(
        "Cannot connect to Ganache. Check config.json."
    )

accounts = w3.eth.accounts

if len(accounts) < 3:
    raise SystemExit("At least three test accounts are needed.")

passenger, driver, outsider = accounts[:3]

fare = w3.to_wei(
    config["fare_ether"],
    "ether"
)

factory = w3.eth.contract(
    abi=abi,
    bytecode=bytecode
)


def check(condition, description):
    if not condition:
        raise AssertionError(description)

    print("PASS:", description)


def send(function, sender, value=0):
    transaction_hash = function.transact({
        "from": sender,
        "value": value
    })

    receipt = w3.eth.wait_for_transaction_receipt(
        transaction_hash,
        timeout=60
    )

    check(
        receipt.status == 1,
        "Transaction succeeded"
    )

    return receipt


def expect_revert(function, sender, value, message):
    # Simulate the operation without changing the blockchain.
    try:
        function.call({
            "from": sender,
            "value": value
        })
    except Exception as error:
        # An unrelated connection error must not count as success.
        if message not in str(error):
            raise

        print("PASS: Rejected -", message)
        return

    raise AssertionError(
        "Operation should have been rejected: " + message
    )


def deploy():
    receipt = send(
        factory.constructor(driver, fare),
        passenger
    )

    contract = w3.eth.contract(
        address=receipt.contractAddress,
        abi=abi
    )

    print("Contract:", contract.address)

    return contract


def test_completed_journey():
    print("\nTEST GROUP: COMPLETED JOURNEY")

    contract = deploy()

    check(
        contract.functions.state().call() == 0,
        "Initial state is Available"
    )

    check(
        contract.functions.driver().call() == driver,
        "Assigned driver is correct"
    )

    check(
        contract.functions.fare().call() == fare,
        "Stored fare is correct"
    )

    expect_revert(
        contract.functions.acceptJourney(),
        driver,
        0,
        "Journey not booked"
    )

    expect_revert(
        contract.functions.bookJourney(),
        driver,
        fare,
        "Driver cannot book"
    )

    expect_revert(
        contract.functions.bookJourney(),
        passenger,
        fare - 1,
        "Send exact fare"
    )

    expect_revert(
        contract.functions.bookJourney(),
        passenger,
        fare + 1,
        "Send exact fare"
    )

    send(
        contract.functions.bookJourney(),
        passenger,
        fare
    )

    check(
        contract.functions.state().call() == 1,
        "State is Booked"
    )

    check(
        contract.functions.passenger().call() == passenger,
        "Passenger is recorded"
    )

    check(
        w3.eth.get_balance(contract.address) == fare,
        "Contract holds the deposit"
    )

    expect_revert(
        contract.functions.bookJourney(),
        outsider,
        fare,
        "Journey unavailable"
    )

    expect_revert(
        contract.functions.acceptJourney(),
        outsider,
        0,
        "Only driver"
    )

    expect_revert(
        contract.functions.completeJourney(),
        passenger,
        0,
        "Journey not accepted"
    )

    expect_revert(
        contract.functions.cancelBooking(),
        outsider,
        0,
        "Only passenger"
    )

    send(
        contract.functions.acceptJourney(),
        driver
    )

    check(
        contract.functions.state().call() == 2,
        "State is Accepted"
    )

    expect_revert(
        contract.functions.acceptJourney(),
        driver,
        0,
        "Journey not booked"
    )

    expect_revert(
        contract.functions.cancelBooking(),
        passenger,
        0,
        "Cannot cancel"
    )

    expect_revert(
        contract.functions.completeJourney(),
        outsider,
        0,
        "Only passenger"
    )

    # Measure after acceptance because the driver paid gas
    # for the acceptance transaction.
    driver_before = w3.eth.get_balance(driver)

    send(
        contract.functions.completeJourney(),
        passenger
    )

    driver_after = w3.eth.get_balance(driver)

    check(
        driver_after - driver_before == fare,
        "Driver received the fare"
    )

    check(
        contract.functions.state().call() == 3,
        "State is Completed"
    )

    check(
        w3.eth.get_balance(contract.address) == 0,
        "Contract balance is zero"
    )

    expect_revert(
        contract.functions.completeJourney(),
        passenger,
        0,
        "Journey not accepted"
    )

    expect_revert(
        contract.functions.bookJourney(),
        passenger,
        fare,
        "Journey unavailable"
    )


def test_cancelled_journey():
    print("\nTEST GROUP: CANCELLED JOURNEY")

    contract = deploy()

    send(
        contract.functions.bookJourney(),
        passenger,
        fare
    )

    before = w3.eth.get_balance(passenger)

    receipt = send(
        contract.functions.cancelBooking(),
        passenger
    )

    after = w3.eth.get_balance(passenger)

    gas_cost = (
        receipt.gasUsed
        * receipt.effectiveGasPrice
    )

    check(
        after == before + fare - gas_cost,
        "Passenger received refund minus transaction gas"
    )

    check(
        contract.functions.state().call() == 4,
        "State is Cancelled"
    )

    check(
        w3.eth.get_balance(contract.address) == 0,
        "Contract is empty after refund"
    )

    expect_revert(
        contract.functions.cancelBooking(),
        passenger,
        0,
        "Cannot cancel"
    )

    expect_revert(
        contract.functions.acceptJourney(),
        driver,
        0,
        "Journey not booked"
    )

    expect_revert(
        contract.functions.bookJourney(),
        passenger,
        fare,
        "Journey unavailable"
    )


def test_invalid_setup():
    print("\nTEST GROUP: INVALID SETUP")

    invalid_cases = [
        (
            "0x0000000000000000000000000000000000000000",
            fare,
            "Invalid driver"
        ),
        (
            driver,
            0,
            "Invalid fare"
        )
    ]

    for selected_driver, selected_fare, message in invalid_cases:
        try:
            factory.constructor(
                selected_driver,
                selected_fare
            ).estimate_gas({
                "from": passenger
            })
        except Exception as error:
            if message not in str(error):
                raise

            print("PASS: Rejected -", message)
        else:
            raise AssertionError(
                "Invalid setup was accepted"
            )


if __name__ == "__main__":
    print("Connected to Ganache")
    print("Chain ID:", w3.eth.chain_id)
    print("Passenger:", passenger)
    print("Driver:", driver)
    print("Third account:", outsider)

    test_invalid_setup()
    test_completed_journey()
    test_cancelled_journey()

    print("\nAll implemented checks passed.")