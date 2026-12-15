from django.contrib import admin
from core.models.financial_plan import FinancialPlan
from core.models.account import Account
from core.models.projection_report import ProjectionReport
from core.models.cash_flow_entry import CashFlowEntry

admin.site.register([FinancialPlan, Account, ProjectionReport, CashFlowEntry])
