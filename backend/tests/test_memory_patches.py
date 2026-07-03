from backend.app.db_store import DatabaseDecisionStore
from backend.app.schemas import CreateDecisionRequest


def test_generated_memory_patch_is_listed_as_pending(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'memory-patches.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买显示器", mode="report"))

    patches = store.list_memory_patches(status="pending")

    assert len(patches) == 1
    assert patches[0].id == decision.latest_report.memory_patch.id
    assert patches[0].source_decision_id == decision.id
    assert patches[0].status == "pending"


def test_approving_memory_patch_creates_long_term_memory_item(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'approve-memory.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买显示器", mode="report"))
    patch = decision.latest_report.memory_patch

    approved = store.approve_memory_patch(patch.id)
    memory_items = store.list_memory_items()

    assert approved.status == "approved"
    assert len(memory_items) == 1
    assert memory_items[0].content == patch.proposed_update
    assert memory_items[0].evidence_decision_ids == [decision.id]


def test_rejecting_memory_patch_does_not_create_memory_item(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'reject-memory.db'}"
    store = DatabaseDecisionStore(database_url=database_url, seed_defaults=False)
    decision = store.create_decision(CreateDecisionRequest(goal="目标：帮我判断是否应该买显示器", mode="report"))
    patch = decision.latest_report.memory_patch

    rejected = store.reject_memory_patch(patch.id)

    assert rejected.status == "rejected"
    assert store.list_memory_items() == []
