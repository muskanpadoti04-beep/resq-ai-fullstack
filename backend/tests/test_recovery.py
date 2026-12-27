from tests.api_base import ApiCase


class FireGoesAway(ApiCase):
    def room(self, rid):
        return self.operator.get(f"/api/rooms/{rid}").json()

    def test_resolve_clears_fire_smoke_and_risk(self):
        inc = self.simulate()
        hot = self.room(inc["room_id"])
        self.assertEqual(hot["fire_status"], "active")
        self.assertGreater(hot["temperature"], 60)
        self.operator.post(f"/api/incidents/{inc['incident_id']}/resolve")
        cool = self.room(inc["room_id"])
        self.assertEqual(cool["fire_status"], "none")
        self.assertLessEqual(cool["temperature"], 30)
        self.assertLessEqual(cool["smoke_level"], 8)
        self.assertIn(cool["risk_level"], ("Safe", "Moderate"))

    def test_complete_rescue_clears_fire(self):
        inc = self.simulate()
        team = self.standby_teams()[0]
        self.operator.post(f"/api/rescue-teams/{team}/dispatch", params={"incident_id": inc["incident_id"]})
        self.operator.post(f"/api/rescue-teams/{team}/arrive")
        self.operator.post(f"/api/rescue-teams/{team}/complete-rescue")
        self.assertEqual(self.room(inc["room_id"])["fire_status"], "none")

    def test_resolve_all_clears_everything_and_keeps_history(self):
        for _ in range(3):
            self.simulate()
        total = len(self.operator.get("/api/incidents").json())
        r = self.operator.post("/api/incidents/resolve-all").json()
        self.assertGreaterEqual(r["incidents_resolved"], 3)
        self.assertEqual(self.operator.get("/api/incidents/active").json(), [])
        self.assertEqual(len(self.operator.get("/api/incidents").json()), total)      # history kept
        rooms = self.operator.get("/api/rooms").json()
        self.assertFalse([x for x in rooms if x["fire_status"] != "none" or x["risk_level"] in ("High Risk", "Critical")])
        self.assertTrue(all(t["status"] == "Standby" for t in self.operator.get("/api/rescue-teams").json()))

    def test_viewer_cannot_resolve_all(self):
        self.assertEqual(self.viewer.post("/api/incidents/resolve-all").status_code, 403)

    def test_second_incident_in_same_room_keeps_fire_until_both_closed(self):
        from app.database.db import SessionLocal
        from app.models import models as m
        a = self.simulate()
        db = SessionLocal()
        src = db.query(m.Incident).filter_by(incident_id=a["incident_id"]).first()
        db.add(m.Incident(incident_id="INC-TWIN-1", building_id=src.building_id, floor=src.floor, room_id=src.room_id,
                          severity="High", detected_at=src.detected_at, risk_score=70, risk_level="High Risk",
                          status="active", lifecycle="Detected"))
        db.commit(); db.close()
        self.operator.post(f"/api/incidents/{a['incident_id']}/resolve")
        self.assertEqual(self.room(a["room_id"])["fire_status"], "active")
        self.operator.post("/api/incidents/INC-TWIN-1/resolve")
        self.assertEqual(self.room(a["room_id"])["fire_status"], "none")