import json
import time
from datetime import datetime
from uuid import uuid4

import allure
import requests


@allure.feature("销售接口")
@allure.story("采购入库销售出库")
@allure.title("端到端业务流：采购入库5→销售出库3(剩2)→超卖10拦截(8000004)→删销售单冲销(回5)")
def test_interface_sales_flow(base_url, login_interface, material_cleaner, db_conn):
    token = login_interface["token"]
    headers = {"x-access-token": token, "Content-Type": "application/json"}
    sup_name = f"供应商{uuid4().hex[:8]}"
    supplier_id = None
    customer_id = None
    in_depot_head_id = None
    out_depot_head_id = None

    try:
        time.sleep(2)
        with allure.step("新增供应商"):
            response_add_supplier = requests.post(
                f"{base_url}/jshERP-boot/supplier/add",
                headers=headers,
                json={"supplier": sup_name, "type": "供应商"},
                timeout=10,
            )
            assert response_add_supplier.status_code == 200
            assert response_add_supplier.json()["code"] == 200

        time.sleep(2)
        with allure.step("查询供应商拿 supplier_id"):
            response_list = requests.get(
                f"{base_url}/jshERP-boot/supplier/list",
                params={
                    "search": json.dumps(
                        {"supplier": sup_name, "type": "供应商"},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                headers=headers,
                timeout=10,
            )
            assert response_list.status_code == 200
            list_result = response_list.json()
            assert list_result["code"] == 200

            sup_row = list_result["data"]["rows"][0]
            assert sup_row["supplier"] == sup_name
            supplier_id = sup_row["id"]

        mat_name = f"商品{uuid4().hex[:8]}"
        barcode = str(uuid4().int)[:18]
        material_cleaner(mat_name)

        time.sleep(2)
        with allure.step("新增商品"):
            response_material_add = requests.post(
                f"{base_url}/jshERP-boot/material/add",
                headers=headers,
                json={
                    "name": mat_name,
                    "standard": "500ml",
                    "unit": "瓶",
                    "meList": [{"barCode": barcode, "commodityUnit": "瓶", "sku": ""}],
                    "stock": [],
                    "sortList": [],
                    "meDeleteIdList": [],
                },
                timeout=10,
            )
            assert response_material_add.status_code == 200
            assert response_material_add.json()["code"] == 200

        time.sleep(2)
        with allure.step("查询商品拿 material_id"):
            response_material_list = requests.get(
                f"{base_url}/jshERP-boot/material/list",
                params={
                    "search": json.dumps(
                        {"materialParam": mat_name},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                headers=headers,
                timeout=10,
            )
            assert response_material_list.status_code == 200
            mat_list_result = response_material_list.json()
            assert mat_list_result["code"] == 200

            mat_row = mat_list_result["data"]["rows"][0]
            assert mat_row["name"] == mat_name
            material_id = mat_row["id"]

        time.sleep(2)
        with allure.step("新增客户"):
            customer_name = f"测试客户{uuid4().hex[:8]}"
            response_add_customer = requests.post(
                f"{base_url}/jshERP-boot/supplier/add",
                headers=headers,
                json={"supplier": customer_name, "type": "客户"},
                timeout=10,
            )
            assert response_add_customer.status_code == 200
            assert response_add_customer.json()["code"] == 200

        time.sleep(2)
        with allure.step("查询客户拿 customer_id"):
            response_list = requests.get(
                f"{base_url}/jshERP-boot/supplier/list",
                params={
                    "search": json.dumps(
                        {"supplier": customer_name, "type": "客户"},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                headers=headers,
                timeout=10,
            )
            assert response_list.status_code == 200
            list_result = response_list.json()
            assert list_result["code"] == 200

            cust_row = list_result["data"]["rows"][0]
            assert cust_row["supplier"] == customer_name
            customer_id = cust_row["id"]

        bill_no = f"CGRK{uuid4().hex[:10].upper()}"
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        info = {
            "defaultNumber": bill_no,
            "number": bill_no,
            "organId": supplier_id,
            "operTime": now_str,
            "type": "入库",
            "subType": "采购",
            "accountId": 17,
            "changeAmount": -50,
            "totalPrice": -50,
            "discount": 0,
            "discountMoney": 0,
            "discountLastMoney": 50,
            "otherMoney": 0,
            "debt": 0,
            "accountIdList": "",
            "accountMoneyList": "",
            "fileName": "",
            "status": "0",
        }
        detail_rows = [
            {
                "name": mat_name,
                "unit": "瓶",
                "barCode": barcode,
                "depotId": "14",
                "operNumber": 5,
                "unitPrice": 10,
                "allPrice": 50,
                "taxRate": 0,
                "taxMoney": 0,
                "taxLastMoney": 50,
                "remark": "",
                "linkId": "",
            }
        ]
        payload = {
            "info": json.dumps(info, ensure_ascii=False),
            "rows": json.dumps(detail_rows, ensure_ascii=False),
        }

        time.sleep(2)
        with allure.step("新增采购入库单（数量5）"):
            response_addDepotHeadAndDetail = requests.post(
                f"{base_url}/jshERP-boot/depotHead/addDepotHeadAndDetail",
                headers=headers,
                json=payload,
                timeout=10,
            )
            assert response_addDepotHeadAndDetail.status_code == 200
            assert response_addDepotHeadAndDetail.json()["code"] == 200
            assert response_addDepotHeadAndDetail.json()["msg"] == "操作成功"

        time.sleep(2)
        with allure.step("查询入库单拿 head_id"):
            response_depotHeadList = requests.get(
                f"{base_url}/jshERP-boot/depotHead/list",
                params={
                    "search": json.dumps(
                        {"number": bill_no, "type": "入库", "subType": "采购"},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                headers=headers,
                timeout=10,
            )
            assert response_depotHeadList.status_code == 200
            dh_list_result = response_depotHeadList.json()
            assert dh_list_result["code"] == 200

            dh_row = dh_list_result["data"]["rows"][0]
            assert dh_row["number"] == bill_no
            in_depot_head_id = dh_row["id"]

        time.sleep(2)
        with allure.step("入库后双重断言：接口 stock=5 且 DB current_number=5"):
            response_material_list_again = requests.get(
                f"{base_url}/jshERP-boot/material/list",
                headers=headers,
                params={
                    "search": json.dumps(
                        {"materialParam": mat_name},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                timeout=10,
            )
            assert response_material_list_again.status_code == 200
            mat_again_result = response_material_list_again.json()
            assert mat_again_result["code"] == 200

            mat_again_row = mat_again_result["data"]["rows"][0]
            assert mat_again_row["name"] == mat_name
            assert mat_again_row["stock"] == 5

            with db_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT * FROM jsh_material_current_stock
                    WHERE material_id = %s AND depot_id = 14 AND delete_flag = '0'
                    """,
                    (material_id,),
                )
                cur_row = cur.fetchone()
                assert cur_row is not None, "DB 库存表未查到记录"
                assert float(cur_row["current_number"]) == 5

        out_bill_no = f"XSCK{uuid4().hex[:10].upper()}"
        time.sleep(2)
        with allure.step("销售出库3件"):
            out_info = {
                "defaultNumber": out_bill_no,
                "number": out_bill_no,
                "organId": customer_id,
                "operTime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "出库",
                "subType": "销售",
                "accountId": 17,
                "changeAmount": 30,
                "totalPrice": 30,
                "discount": 0,
                "discountMoney": 0,
                "discountLastMoney": 30,
                "otherMoney": 0,
                "debt": 0,
                "accountIdList": "",
                "accountMoneyList": "",
                "fileName": "",
                "salesMan": "",
                "status": "0",
            }
            out_rows = [
                {
                    "name": mat_name,
                    "unit": "瓶",
                    "barCode": barcode,
                    "depotId": "14",
                    "operNumber": 3,
                    "unitPrice": 10,
                    "allPrice": 30,
                    "taxRate": 0,
                    "taxMoney": 0,
                    "taxLastMoney": 30,
                    "remark": "",
                    "linkId": "",
                }
            ]
            out_payload = {
                "info": json.dumps(out_info, ensure_ascii=False),
                "rows": json.dumps(out_rows, ensure_ascii=False),
            }
            response_add_out = requests.post(
                f"{base_url}/jshERP-boot/depotHead/addDepotHeadAndDetail",
                headers=headers,
                json=out_payload,
                timeout=10,
            )
            assert response_add_out.status_code == 200
            assert response_add_out.json()["code"] == 200
            assert response_add_out.json()["msg"] == "操作成功"

        time.sleep(2)
        with allure.step("查询出库单拿 out_depot_head_id"):
            response_out_list = requests.get(
                f"{base_url}/jshERP-boot/depotHead/list",
                params={
                    "search": json.dumps(
                        {"number": out_bill_no, "type": "出库", "subType": "销售"},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                headers=headers,
                timeout=10,
            )
            assert response_out_list.status_code == 200
            out_list_result = response_out_list.json()
            assert out_list_result["code"] == 200

            out_dh_row = out_list_result["data"]["rows"][0]
            assert out_dh_row["number"] == out_bill_no
            out_depot_head_id = out_dh_row["id"]

        time.sleep(2)
        with allure.step("出库后双重断言：接口 stock=2 且 DB current_number=2"):
            response_material_after_out = requests.get(
                f"{base_url}/jshERP-boot/material/list",
                headers=headers,
                params={
                    "search": json.dumps(
                        {"materialParam": mat_name},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                timeout=10,
            )
            assert response_material_after_out.status_code == 200
            mat_after_out = response_material_after_out.json()
            assert mat_after_out["code"] == 200

            mat_out_row = mat_after_out["data"]["rows"][0]
            assert mat_out_row["name"] == mat_name
            assert mat_out_row["stock"] == 2

            with db_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT * FROM jsh_material_current_stock
                    WHERE material_id = %s AND depot_id = 14 AND delete_flag = '0'
                    """,
                    (material_id,),
                )
                cur_row = cur.fetchone()
                assert cur_row is not None, "DB 库存表未查到记录"
                assert float(cur_row["current_number"]) == 2
        with allure.step("前置校验：系统配置已关闭负库存（minus_stock_flag='0'）"):
            with db_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT minus_stock_flag FROM jsh_system_config
                    WHERE delete_flag = '0' LIMIT 1
                    """
                )
                cfg_row = cur.fetchone()
                assert cfg_row is not None, "未查到有效 jsh_system_config 记录"
                assert cfg_row["minus_stock_flag"] == "0", (
                    f"当前未关闭负库存，minus_stock_flag={cfg_row['minus_stock_flag']}"
                )

        time.sleep(2)
        with allure.step("构造超卖销售出库单（数量10 > 当前库存2），断言被拦截且库存/单据不受影响"):
            new_out_bill_no = f"XSCK{uuid4().hex[:10].upper()}"
            out_info = {
                "defaultNumber": new_out_bill_no,
                "number": new_out_bill_no,
                "organId": customer_id,
                "operTime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "type": "出库",
                "subType": "销售",
                "accountId": 17,
                "changeAmount": 100,
                "totalPrice": 100,
                "discount": 0,
                "discountMoney": 0,
                "discountLastMoney": 100,
                "otherMoney": 0,
                "debt": 0,
                "accountIdList": "",
                "accountMoneyList": "",
                "fileName": "",
                "salesMan": "",
                "status": "0",
            }
            out_rows = [
                {
                    "name": mat_name,
                    "unit": "瓶",
                    "barCode": barcode,
                    "depotId": "14",
                    "operNumber": 10,
                    "unitPrice": 10,
                    "allPrice": 100,
                    "taxRate": 0,
                    "taxMoney": 0,
                    "taxLastMoney": 100,
                    "remark": "",
                    "linkId": "",
                }
            ]
            out_payload = {
                "info": json.dumps(out_info, ensure_ascii=False),
                "rows": json.dumps(out_rows, ensure_ascii=False),
            }
            response_add_out = requests.post(
                f"{base_url}/jshERP-boot/depotHead/addDepotHeadAndDetail",
                headers=headers,
                json=out_payload,
                timeout=10,
            )
            assert response_add_out.status_code == 200
            assert response_add_out.json()["code"] == 8000004
            assert (
                mat_name in response_add_out.json()["data"]["message"]
                and "库存不足" in response_add_out.json()["data"]["message"]
            )

            with allure.step("直查 DB 确认当前库存仍为 2"):
                with db_conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT * FROM jsh_material_current_stock
                        WHERE material_id = %s AND depot_id = 14 AND delete_flag = '0'
                        """,
                        (material_id,),
                    )
                    cur_row = cur.fetchone()
                    assert cur_row is not None, "DB 库存表未查到记录"
                    assert float(cur_row["current_number"]) == 2

            with allure.step("直查 DB 确认超卖单没有落库"):
                with db_conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT * FROM jsh_depot_head
                        WHERE number = %s
                        """,
                        (new_out_bill_no,),
                    )
                    cur_row = cur.fetchone()
                    assert cur_row is None, "超卖单不应落库，但 jsh_depot_head 查到了记录"

        deleted_out_id = out_depot_head_id
        time.sleep(2)
        with allure.step("显式删除销售出库单（3件）触发库存冲销"):
            response_delete_out = requests.delete(
                f"{base_url}/jshERP-boot/depotHead/deleteBatch",
                headers=headers,
                params={"ids": out_depot_head_id},
                timeout=10,
            )
            assert response_delete_out.status_code == 200
            delete_out_result = response_delete_out.json()
            assert delete_out_result["code"] == 200
            assert delete_out_result["data"]["message"] == "成功"
            out_depot_head_id = None

        with allure.step("冲销后双重断言：出库单已逻辑删除且库存还原回 5"):
            with db_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, delete_flag FROM jsh_depot_head
                    WHERE id = %s
                    """,
                    (deleted_out_id,),
                )
                cur_row = cur.fetchone()
                assert cur_row is not None, f"DB 未查到销售出库单 id={deleted_out_id}"
                assert cur_row["delete_flag"] == "1"

            time.sleep(2)
            response_material_after_reverse = requests.get(
                f"{base_url}/jshERP-boot/material/list",
                headers=headers,
                params={
                    "search": json.dumps(
                        {"materialParam": mat_name},
                        ensure_ascii=False,
                    ),
                    "currentPage": 1,
                    "pageSize": 10,
                },
                timeout=10,
            )
            assert response_material_after_reverse.status_code == 200
            mat_reverse_result = response_material_after_reverse.json()
            assert mat_reverse_result["code"] == 200
            matched_mat = [r for r in mat_reverse_result["data"]["rows"] if r["name"] == mat_name]
            assert len(matched_mat) == 1, f"删单后商品应仍存在，实际: {mat_reverse_result}"
            assert matched_mat[0]["stock"] == 5, f"冲销后接口库存应还原为 5，实际: {matched_mat[0]['stock']}"

            with db_conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT * FROM jsh_material_current_stock
                    WHERE material_id = %s AND depot_id = 14 AND delete_flag = '0'
                    """,
                    (material_id,),
                )
                cur_row = cur.fetchone()
                assert cur_row is not None, "DB 库存表未查到记录"
                assert float(cur_row["current_number"]) == 5

    finally:
        if out_depot_head_id is not None:
            time.sleep(2)
            response_delete_out = requests.delete(
                f"{base_url}/jshERP-boot/depotHead/deleteBatch",
                headers=headers,
                params={"ids": out_depot_head_id},
                timeout=10,
            )
            assert response_delete_out.status_code == 200
            delete_out_result = response_delete_out.json()
            assert delete_out_result["code"] == 200
            assert delete_out_result["data"]["message"] == "成功"

        if in_depot_head_id is not None:
            time.sleep(2)
            response_delete_in = requests.delete(
                f"{base_url}/jshERP-boot/depotHead/deleteBatch",
                headers=headers,
                params={"ids": in_depot_head_id},
                timeout=10,
            )
            assert response_delete_in.status_code == 200
            delete_in_result = response_delete_in.json()
            assert delete_in_result["code"] == 200
            assert delete_in_result["data"]["message"] == "成功"

        if customer_id is not None:
            time.sleep(2)
            response_delete_customer = requests.delete(
                f"{base_url}/jshERP-boot/supplier/delete",
                headers=headers,
                params={"id": customer_id},
                timeout=10,
            )
            assert response_delete_customer.status_code == 200
            delete_cust_result = response_delete_customer.json()
            assert delete_cust_result["code"] == 200
            assert delete_cust_result["data"]["message"] == "成功"

        if supplier_id is not None:
            time.sleep(2)
            response_delete_supplier = requests.delete(
                f"{base_url}/jshERP-boot/supplier/delete",
                headers=headers,
                params={"id": supplier_id},
                timeout=10,
            )
            assert response_delete_supplier.status_code == 200
            delete_sup_result = response_delete_supplier.json()
            assert delete_sup_result["code"] == 200
            assert delete_sup_result["data"]["message"] == "成功"