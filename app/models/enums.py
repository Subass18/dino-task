import enum


class OwnerType(str, enum.Enum):
    user = "user"
    system = "system"


class TransactionType(str, enum.Enum):
    topup = "topup"
    bonus = "bonus"
    spend = "spend"
