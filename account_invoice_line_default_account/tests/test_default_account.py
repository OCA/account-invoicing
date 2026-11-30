#  Copyright 2022 Simone Rubino - TAKOBI
#  License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from .common import DefaultAccountCases, DefaultAccountCommon


class TestDefaultAccount(DefaultAccountCases, DefaultAccountCommon):
    _move_type = "out_invoice"
