"""A tiny in-memory imitation of the Supabase client, for unit tests.

WHY: tests should run in seconds, offline, without touching a real database.
It supports exactly the query methods our services use:
  table(name).select/insert/update/upsert/delete + eq/in_/lt/order/limit + execute
  rpc(name, params).execute()  (handlers registered per test)
"""
import itertools
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace


class FakeDB:
    def __init__(self):
        self.tables: dict[str, list[dict]] = {}
        self.rpc_handlers = {}
        self.rpc_calls: list[tuple[str, dict]] = []
        self._ids = itertools.count(1)

    def table(self, name):
        return _Query(self, name)

    def rpc(self, name, params):
        self.rpc_calls.append((name, params))
        handler = self.rpc_handlers[name]
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=handler(self, params)))

    def rows(self, name):
        return self.tables.setdefault(name, [])

    def add(self, _table, **row):
        """Test helper: insert a row directly, filling id/created_at.
        (`_table` not `name`, because rows themselves often have a `name` column.)"""
        return self._fill(_table, row)

    def _fill(self, name, row):
        row = dict(row)
        if "id" not in row:
            row["id"] = next(self._ids) if name == "complaints" else str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        row.setdefault("created_at", now)
        if name == "complaints":
            row.setdefault("updated_at", now)
        if name == "technicians":
            row.setdefault("active", True)
        self.rows(name).append(row)
        return row


class _Query:
    def __init__(self, db, name):
        self.db, self.name = db, name
        self.filters, self.action, self.payload = [], "select", None
        self._order, self._limit, self._on_conflict = None, None, None

    # ---- actions
    def select(self, *_):
        self.action = "select"; return self

    def insert(self, payload):
        self.action, self.payload = "insert", payload; return self

    def update(self, payload):
        self.action, self.payload = "update", payload; return self

    def upsert(self, payload, on_conflict=""):
        self.action, self.payload, self._on_conflict = "upsert", payload, on_conflict; return self

    def delete(self):
        self.action = "delete"; return self

    # ---- filters
    def eq(self, col, val):
        self.filters.append(lambda r: r.get(col) == val); return self

    def in_(self, col, vals):
        vals = list(vals); self.filters.append(lambda r: r.get(col) in vals); return self

    def lt(self, col, val):
        self.filters.append(lambda r: r.get(col) is not None and r.get(col) < val); return self

    def order(self, col, desc=False):
        self._order = (col, desc); return self

    def limit(self, n):
        self._limit = n; return self

    # ---- run
    def _matching(self):
        return [r for r in self.db.rows(self.name) if all(f(r) for f in self.filters)]

    def execute(self):
        rows = self.db.rows(self.name)
        if self.action == "insert":
            items = self.payload if isinstance(self.payload, list) else [self.payload]
            data = [self.db._fill(self.name, i) for i in items]
        elif self.action == "upsert":
            keys = [k.strip() for k in self._on_conflict.split(",")]
            data = []
            for item in self.payload:
                existing = next((r for r in rows if all(r.get(k) == item.get(k) for k in keys)), None)
                if existing:
                    existing.update(item); data.append(existing)
                else:
                    data.append(self.db._fill(self.name, item))
        elif self.action == "update":
            data = self._matching()
            for r in data:
                r.update(self.payload)
        elif self.action == "delete":
            data = self._matching()
            self.db.tables[self.name] = [r for r in rows if r not in data]
        else:
            data = self._matching()
            if self._order:
                col, desc = self._order
                data = sorted(data, key=lambda r: (r.get(col) is None, str(r.get(col))), reverse=desc)
            if self._limit:
                data = data[: self._limit]
            data = [dict(r) for r in data]  # copies, like a real API response
        return SimpleNamespace(data=[dict(r) for r in data])
