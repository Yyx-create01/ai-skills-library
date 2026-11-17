"""Synthetic grouping and receipt-recovery invariants; no advertising calls."""
import copy
import json
import unittest
from pathlib import Path
import sp_batch as b
import sp_test as s

ROOT = Path(__file__).resolve().parents[1]


def settings():
    return s.read(ROOT/"assets/batch-settings.json")


def queue(n=8):
    return [{"term":f"example connector {i}","match":"EXACT" if i%2 else "PHRASE","theme":"synthetic","evidence":"synthetic reviewed product","source":"historical"} for i in range(n)]


def successful_response(packet, first_id=1001):
    rows = []
    for i, binding in enumerate(packet["bindings"]):
        item = binding["item"]
        row = dict(item, index=i, code="SUCCESS")
        stage = packet["stage"]
        row[{"campaigns":"campaignId","groups":"adGroupId","ads":"adId","keywords":"targetId"}[stage]] = str(first_id+i)
        if stage == "ads":
            row["creative"] = copy.deepcopy(row["creative"])
            row["creative"]["productCreative"]["productCreativeSettings"]["advertisedProduct"]["resolvedProductId"] = "B000000001"
        if stage == "keywords":
            row["targetDetails"] = {"keywordTarget":{"keyword":item["keyword"],"matchType":item["matchType"]}}
            row["bid"] = {"bid":item["bid"]}
            row = {"index":i,"target":row}
        rows.append(row)
    body = {"success":rows,"error":[]} if packet["stage"] == "keywords" else {"apiResult":list(reversed(rows))}
    return {"code":1,"data":{"code":1,"success":True,"data":body},"success":True}


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.plan = b.group(queue(), settings())
        self.ledger = b.new_ledger(self.plan)

    def test_requested_count_and_budget_independent_of_word_count(self):
        cfg = settings(); cfg.update(campaign_count=30, daily_budget_limit=60)
        plan = b.group(queue(240), cfg)
        self.assertEqual(plan["summary"]["campaign_count"], 30)
        self.assertEqual(plan["summary"]["keyword_count"], 240)
        self.assertEqual(plan["summary"]["daily_budget_total"], 60)
        self.assertEqual(plan["summary"]["minimum_words"], 8)
        self.assertEqual(plan["summary"]["maximum_words"], 8)

    def test_daily_budget_conflict_rejected(self):
        cfg=settings();cfg["daily_budget_limit"]=5
        with self.assertRaises(s.InputError): b.group(queue(),cfg)
        cfg=settings();cfg["first_round_limit"]=50
        with self.assertRaises(s.InputError): b.group(queue(),cfg)

    def test_strategy_and_top_bid(self):
        checked=s.preflight(self.plan)
        self.assertAlmostEqual(checked["campaigns"][0]["effective_bids"][0]["placement_bids"]["top"],1.2)
        packet=b.prepare(self.plan,self.ledger,"campaigns")["requests"][0]
        item=packet["request"]["params"]["campaigns"][0]
        self.assertEqual(item["state"],"PAUSED")
        self.assertEqual(item["optimizations"]["bidSettings"]["bidStrategy"],"SALES_DOWN_ONLY")

    def test_packet_limits_include_utf8_bytes(self):
        packets=b.prepare(self.plan,self.ledger,"campaigns",max_items=2,max_bytes=6000)["requests"]
        self.assertEqual(len(packets),2)
        for packet in packets:
            self.assertLessEqual(len(json.dumps(packet,ensure_ascii=False).encode()),6000)

    def test_reversed_response_index_maps_correct_id(self):
        packet=b.prepare(self.plan,self.ledger,"campaigns")["requests"][0]
        ledger=b.record(self.plan,self.ledger,packet,successful_response(packet))
        self.assertEqual(ledger["entities"][packet["bindings"][0]["key"]]["id"],"1001")
        self.assertEqual(b.prepare(self.plan,ledger,"campaigns")["item_count"],0)
        self.assertEqual(b.record(self.plan,ledger,packet,successful_response(packet)),ledger)

    def test_partial_failure_retry_only_failed(self):
        packet=b.prepare(self.plan,self.ledger,"campaigns")["requests"][0]
        response=successful_response(packet)
        response["data"]["data"]["apiResult"][0]={"index":3,"code":"ERROR","message":"synthetic failure"}
        ledger=b.record(self.plan,self.ledger,packet,response)
        retry=b.prepare(self.plan,ledger,"campaigns")
        self.assertEqual(retry["item_count"],1)
        self.assertEqual(retry["requests"][0]["bindings"][0]["key"],"campaigns:c004")

    def test_unknown_transport_stops_retry(self):
        packet=b.prepare(self.plan,self.ledger,"campaigns")["requests"][0]
        ledger=b.record(self.plan,self.ledger,packet,{"isError":True,"content":[]})
        self.assertTrue(all(x["status"]=="unknown" for x in ledger["entities"].values()))
        with self.assertRaises(s.InputError): b.prepare(self.plan,ledger,"campaigns")

    def test_failure_code_cannot_be_hidden_by_successful_items(self):
        packet=b.prepare(self.plan,self.ledger,"campaigns")["requests"][0]
        response=successful_response(packet);response["code"]=500
        ledger=b.record(self.plan,self.ledger,packet,response)
        self.assertTrue(all(x["status"]=="unknown" for x in ledger["entities"].values()))

    def test_inconsistent_campaign_times_rejected(self):
        cfg=settings();cfg["end_date"]="2030-01-07"
        plan=b.group(queue(),cfg)
        with self.assertRaises(s.InputError):b.prepare(plan,b.new_ledger(plan),"campaigns")

    def test_activation_requires_created_keyword_ids_and_independent_readback(self):
        ledger=self.ledger
        for stage,first in (("campaigns",1001),("groups",2001),("ads",3001),("keywords",4001)):
            packet=b.prepare(self.plan,ledger,stage)["requests"][0]
            ledger=b.record(self.plan,ledger,packet,successful_response(packet,first))
        actual={"campaigns":[],"groups":[],"products":[],"keywords":[]}
        for c in self.plan["campaigns"]:
            cid=b.success_id(ledger,b.entity_key("campaigns",c));gid=b.success_id(ledger,b.entity_key("groups",c))
            actual["campaigns"].append({"campaign_id":cid,"profile_id":self.plan["profile_id"],"portfolio_id":self.plan["portfolio_id"],"name":c["name"],"state":"PAUSED","budget":c["budget"],"bid_strategy":c["bid_strategy"],"placements":c["placements"],"start_date":self.plan["start_date"],"end_date":None})
            actual["groups"].append({"campaign_id":cid,"ad_group_id":gid,"default_bid":c["default_bid"],"state":"ENABLED"})
            actual["products"].append({"campaign_id":cid,"ad_group_id":gid,"ad_id":b.success_id(ledger,b.entity_key("ads",c)),"sku":self.plan["sku"],"asin":self.plan["asin"],"state":"ENABLED"})
            for i,w in enumerate(c["keywords"]):
                actual["keywords"].append({**w,"campaign_id":cid,"ad_group_id":gid,"keyword_id":b.success_id(ledger,b.entity_key("keywords",c,i)),"state":"ENABLED"})
        draft=b.prepare(self.plan,ledger,"activate",readback=actual)
        self.assertEqual(len(draft["requests"][0]["params"]["api_params"]["campaigns"]),4)
        actual["keywords"][0]["keyword_id"]="999999"
        with self.assertRaises(s.InputError):b.prepare(self.plan,ledger,"activate",readback=actual)

    def test_packet_and_plan_mutation_rejected(self):
        packet=b.prepare(self.plan,self.ledger,"campaigns")["requests"][0]
        packet["request"]["params"]["campaigns"][0]["name"]="changed"
        with self.assertRaises(s.InputError):b.record(self.plan,self.ledger,packet,{})
        changed=copy.deepcopy(self.plan);changed["campaigns"][0]["budget"]=1
        with self.assertRaises(s.InputError):b.prepare(changed,self.ledger,"campaigns")

    def test_full_stage_flow_and_keyword_receipts(self):
        ledger=self.ledger
        for stage,first in (("campaigns",1001),("groups",2001),("ads",3001),("keywords",4001)):
            packets=b.prepare(self.plan,ledger,stage)["requests"]
            self.assertEqual(len(packets),1)
            ledger=b.record(self.plan,ledger,packets[0],successful_response(packets[0],first))
            self.assertTrue(all(x["status"]=="success" for x in ledger["entities"].values()))
        self.assertEqual(len(ledger["entities"]),20)
        self.assertEqual(b.prepare(self.plan,ledger,"keywords")["item_count"],0)
        with self.assertRaises(s.InputError):b.prepare(self.plan,ledger,"activate")

    def test_existing_overlap_keeps_audited_evidence(self):
        cfg=settings();cfg["existing_keywords"]=[{"text":"example connector 1","match":"EXACT"}]
        with self.assertRaises(s.InputError):b.group(queue(),cfg)
        cfg.update(allow_existing_overlap=True,existing_overlap_reason="Synthetic explicit authorization")
        self.assertTrue(s.preflight(b.group(queue(),cfg))["ok"])

    def test_wrong_sku_blocks_remaining_stages(self):
        ledger=self.ledger
        for stage,first in (("campaigns",1001),("groups",2001)):
            packet=b.prepare(self.plan,ledger,stage)["requests"][0]
            ledger=b.record(self.plan,ledger,packet,successful_response(packet,first))
        packet=b.prepare(self.plan,ledger,"ads")["requests"][0]
        response=successful_response(packet,3001)
        response["data"]["data"]["apiResult"][0]["creative"]["productCreative"]["productCreativeSettings"]["advertisedProduct"]["resolvedProductId"]="B000000002"
        ledger=b.record(self.plan,ledger,packet,response)
        with self.assertRaises(s.InputError):b.prepare(self.plan,ledger,"keywords")


if __name__=="__main__":
    unittest.main()
