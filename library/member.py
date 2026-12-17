"""Member model for registered library users."""
from library.exceptions import LoanLimitError


class Member:
    """A registered library member."""

    max_loans = 3

    def __init__(
        self,
        member_id: str,
        name: str,
        email: str,
        active: bool = True,
    ) -> None:
        """Create a member after validating name and email.

        Args:
            member_id: Unique ID such as M001.
            name: Member's full name; cannot be blank.
            email: Contact email; must contain @.
            active: Whether the member may borrow books.

        Raises:
            ValueError: If the name is blank or the email lacks @.
        """
        if not name.strip():
            raise ValueError("Name cannot be empty.")
        if "@" not in email:
            raise ValueError("Email must contain '@'.")
        self.member_id = member_id
        self.name = name.strip()
        self.email = email.strip()
        self.active = active
        self.active_loans: list[str] = []

    def can_borrow(self) -> bool:
        """Return True if the member is active and under the loan limit."""
        return self.active and len(self.active_loans) < self.max_loans

    def add_loan(self, loan_id: str) -> None:
        """Record an open loan for this member.

        Args:
            loan_id: Loan ID to attach to the member.

        Raises:
            LoanLimitError: If the member is inactive or at the limit.
        """
        if not self.can_borrow():
            if not self.active:
                raise LoanLimitError(
                    f"Member {self.member_id} is inactive and "
                    "cannot borrow."
                )
            raise LoanLimitError(
                f"{self.member_id} has reached the "
                f"{self.max_loans}-loan limit."
            )
        self.active_loans.append(loan_id)

    def remove_loan(self, loan_id: str) -> None:
        """Remove a loan ID from the member's open loans.

        Args:
            loan_id: Loan ID to remove.

        Raises:
            ValueError: If the loan ID is not in active_loans.
        """
        if loan_id not in self.active_loans:
            raise ValueError(
                f"Loan {loan_id} is not active for {self.member_id}."
            )
        self.active_loans.remove(loan_id)

    def deactivate(self) -> None:
        """Set the member inactive so they cannot borrow."""
        self.active = False

    def to_row(self) -> dict[str, str]:
        """Return the member as a CSV-ready dictionary of strings."""
        return {
            "member_id": self.member_id,
            "name": self.name,
            "email": self.email,
            "active": str(self.active),
        }

    @classmethod
    def from_row(cls, row: dict[str, str]) -> "Member":
        """Build a Member from a CSV row dictionary.

        Args:
            row: Mapping with the members.csv columns.

        Returns:
            A validated Member instance with no active loans.

        Raises:
            ValueError: If the active column is not True or False.
            KeyError: If a required column is missing.
        """
        raw_active = str(row["active"]).strip().lower()
        if raw_active == "true":
            active = True
        elif raw_active == "false":
            active = False
        else:
            raise ValueError(
                f"Invalid active value: {row['active']!r}"
            )
        return cls(
            member_id=row["member_id"],
            name=row["name"],
            email=row["email"],
            active=active,
        )

    def __str__(self) -> str:
        """Return a human-readable summary of the member."""
        return (
            f"{self.member_id} | {self.name} ({self.email}) "
            f"\u2013 {len(self.active_loans)}/{self.max_loans} loans"
        )
