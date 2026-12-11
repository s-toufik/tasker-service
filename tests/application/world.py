from datetime import timedelta

from pycraftcore.scheduling.adapter import CronsimCalendar

from tasker_service.application.service.card_action_performer import CardActionPerformer
from tasker_service.application.service.card_graph_runner import CardGraphRunner
from tasker_service.application.service.execution_settings import ExecutionSettings
from tasker_service.application.service.run_canceller import RunCanceller
from tasker_service.application.service.workflow_access import WorkflowAccess
from tasker_service.application.service.workflow_keeper import WorkflowKeeper
from tasker_service.application.use_case.archive_workflow import ArchiveWorkflow
from tasker_service.application.use_case.cancel_run import CancelRun
from tasker_service.application.use_case.delete_favorite import DeleteFavorite
from tasker_service.application.use_case.delete_workflow import DeleteWorkflow
from tasker_service.application.use_case.execute_run import ExecuteRun
from tasker_service.application.use_case.get_run import GetRun
from tasker_service.application.use_case.get_workflow import GetWorkflow
from tasker_service.application.use_case.list_cards import ListCards
from tasker_service.application.use_case.list_favorites import ListFavorites
from tasker_service.application.use_case.list_runs import ListRuns
from tasker_service.application.use_case.list_workflows import ListWorkflows
from tasker_service.application.use_case.pause_workflow import PauseWorkflow
from tasker_service.application.use_case.reap_lost_runs import ReapLostRuns
from tasker_service.application.use_case.resume_workflow import ResumeWorkflow
from tasker_service.application.use_case.run_draft import RunDraft
from tasker_service.application.use_case.run_workflow import RunWorkflow
from tasker_service.application.use_case.save_favorite import SaveFavorite
from tasker_service.application.use_case.save_workflow import SaveWorkflow
from tasker_service.application.use_case.start_due_runs import StartDueRuns
from tasker_service.domain.model.access.requester import Requester
from tasker_service.domain.service.access_policy import AccessPolicy
from tasker_service.domain.service.run_planner import RunPlanner
from tasker_service.domain.service.workflow_rules import WorkflowRules
from tests.cards import CATALOG
from tests.fakes import (
    FakeAgents,
    FakeCode,
    FakeHttp,
    FixedClock,
    InMemoryBook,
    InMemoryFavorites,
    InMemoryQueue,
    InMemoryRuns,
    InMemoryWorkflows,
    NoSleep,
    RecordingOutbox,
)

YOU = Requester("you")
SOMEONE = Requester("someone")
ADMIN = Requester("root", frozenset({"admins"}))


class World:
    def __init__(self, run_timeout: timedelta = timedelta(minutes=5)) -> None:
        self.clock = FixedClock()
        self.workflows = InMemoryWorkflows()
        self.runs = InMemoryRuns()
        self.queue = InMemoryQueue(self.runs, self.clock)
        self.book = InMemoryBook(self.workflows, self.runs)
        self.favorites = InMemoryFavorites()
        self.http = FakeHttp(200, {"count": 2})
        self.outbox = RecordingOutbox()
        self.sleeper = NoSleep()
        policy = AccessPolicy("admins")
        rules = WorkflowRules(CATALOG)
        calendar = CronsimCalendar()
        keeper = WorkflowKeeper(self.workflows, rules, calendar, self.clock)
        access = WorkflowAccess(self.workflows, policy)
        canceller = RunCanceller(self.runs, self.clock)
        settings = ExecutionSettings("pod-a", run_timeout)
        runner = CardGraphRunner(
            RunPlanner(),
            CardActionPerformer(self.http, FakeCode(), FakeAgents(), self.outbox, self.sleeper),
            self.runs,
            self.clock,
        )
        self.list_cards = ListCards(CATALOG)
        self.list_workflows = ListWorkflows(self.workflows, policy)
        self.get_workflow = GetWorkflow(access, self.workflows, rules)
        self.delete = DeleteWorkflow(access, self.workflows, canceller)
        self.list_runs = ListRuns(self.runs, policy)
        self.list_favorites = ListFavorites(self.favorites)
        self.delete_favorite = DeleteFavorite(self.favorites)
        self.save = SaveWorkflow(access, CATALOG, keeper, self.clock)
        self.pause = PauseWorkflow(access, keeper, self.clock)
        self.resume = ResumeWorkflow(access, keeper, self.clock)
        self.archive = ArchiveWorkflow(access, keeper, canceller, self.clock)
        self.run_workflow = RunWorkflow(access, self.runs, rules, self.clock)
        self.run_draft = RunDraft(self.runs, CATALOG, rules, self.clock)
        self.cancel = CancelRun(self.runs, canceller, policy)
        self.get_run = GetRun(self.runs, policy)
        self.execute = ExecuteRun(self.queue, self.runs, runner, self.sleeper, self.clock, settings)
        self.reap = ReapLostRuns(self.queue, self.runs, self.clock)
        self.start_due = StartDueRuns(self.book, self.workflows, rules, calendar, self.clock)
        self.save_favorite = SaveFavorite(self.favorites, CATALOG, self.clock)
