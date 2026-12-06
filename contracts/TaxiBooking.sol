// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract TaxiBooking {
    enum State {
        Available,
        Booked,
        Accepted,
        Completed,
        Cancelled
    }

    address payable public driver;
    address payable public passenger;

    uint256 public fare;
    State public state;

    event JourneyBooked(
        address indexed passenger,
        uint256 amount
    );

    event JourneyAccepted(
        address indexed driver
    );

    event JourneyCompleted(
        address indexed driver,
        uint256 amount
    );

    event BookingCancelled(
        address indexed passenger,
        uint256 amount
    );

    constructor(
        address payable _driver,
        uint256 _fare
    ) {
        require(
            _driver != address(0),
            "Invalid driver"
        );

        require(
            _fare > 0,
            "Invalid fare"
        );

        driver = _driver;
        fare = _fare;
        state = State.Available;
    }

    function bookJourney() external payable {
        require(
            state == State.Available,
            "Journey unavailable"
        );

        require(
            msg.sender != driver,
            "Driver cannot book"
        );

        require(
            msg.value == fare,
            "Send exact fare"
        );

        passenger = payable(msg.sender);
        state = State.Booked;

        emit JourneyBooked(passenger, fare);
    }

    function acceptJourney() external {
        require(
            msg.sender == driver,
            "Only driver"
        );

        require(
            state == State.Booked,
            "Journey not booked"
        );

        state = State.Accepted;

        emit JourneyAccepted(driver);
    }

    function completeJourney() external {
        require(
            msg.sender == passenger,
            "Only passenger"
        );

        require(
            state == State.Accepted,
            "Journey not accepted"
        );

        // Update state before sending Ether.
        state = State.Completed;

        (bool sent, ) = driver.call{
            value: fare
        }("");

        require(sent, "Payment failed");

        emit JourneyCompleted(driver, fare);
    }

    function cancelBooking() external {
        require(
            msg.sender == passenger,
            "Only passenger"
        );

        require(
            state == State.Booked,
            "Cannot cancel"
        );

        // Update state before refunding.
        state = State.Cancelled;

        (bool sent, ) = passenger.call{
            value: fare
        }("");

        require(sent, "Refund failed");

        emit BookingCancelled(passenger, fare);
    }
}