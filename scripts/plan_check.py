#!/usr/bin/env python3
"""Sprawdza plan Terraforma pod kątem zasad piaskownicy, zanim zrobisz `apply`.

Azure Policy odrzuca część zasobów dopiero przy `apply`. Ten skrypt wyłapuje je z planu.

    terraform plan -out=tfplan
    terraform show -json tfplan | python3 scripts/plan_check.py -

Kod wyjścia: 0 = plan zgodny, 1 = złamana zasada, 2 = nie da się odczytać planu.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ALLOWED_LOCATIONS = {"westeurope", "global"}
ALLOWED_VM_SIZE = "Standard_B1s"
MAX_VMS = 1

# Typ w Terraformie -> usługa zakazana polityką Azure.
DENIED_TYPES = {
    "azurerm_firewall": "Azure Firewall",
    "azurerm_virtual_network_gateway": "VPN/ExpressRoute Gateway",
    "azurerm_express_route_circuit": "ExpressRoute",
    "azurerm_bastion_host": "Bastion",
    "azurerm_application_gateway": "Application Gateway",
    "azurerm_nat_gateway": "NAT Gateway",
    "azurerm_cdn_profile": "CDN",
    "azurerm_cdn_frontdoor_profile": "Front Door",
    "azurerm_databricks_workspace": "Databricks",
    "azurerm_synapse_workspace": "Synapse",
    "azurerm_mssql_managed_instance": "SQL Managed Instance",
    "azurerm_machine_learning_workspace": "Machine Learning",
    "azurerm_kusto_cluster": "Data Explorer",
    "azurerm_hdinsight_hadoop_cluster": "HDInsight",
    "azurerm_hdinsight_spark_cluster": "HDInsight",
    "azurerm_cosmosdb_account": "Cosmos DB",
    "azurerm_cognitive_account": "Cognitive Services",
    "azurerm_dedicated_host_group": "Dedicated Host",
    "azurerm_kubernetes_cluster": "AKS",
}

VM_TYPES = {
    "azurerm_linux_virtual_machine": "size",
    "azurerm_windows_virtual_machine": "size",
    "azurerm_virtual_machine": "vm_size",
}


def find_violations(plan: dict) -> list[str]:
    """Zwraca listę złamanych zasad dla stanu, który powstałby po `apply`."""
    violations = []
    vms = []
    for change in plan.get("resource_changes", []):
        if change.get("mode") != "managed":
            continue
        address, kind = change["address"], change["type"]
        actions = change["change"]["actions"]
        after = change["change"].get("after")

        if kind == "azurerm_resource_group" and actions != ["no-op"]:
            violations.append(f"{address}: grupy zasobów nie tworzysz ani nie zmieniasz (data)")
        if after is None:  # zasób jest usuwany
            continue

        if kind in DENIED_TYPES:
            violations.append(f"{address}: zakazana usługa {DENIED_TYPES[kind]}")

        location = after.get("location")
        if location and location.replace(" ", "").lower() not in ALLOWED_LOCATIONS:
            violations.append(f"{address}: region '{location}', dozwolony tylko westeurope")

        if kind in VM_TYPES:
            vms.append(address)
            size = after.get(VM_TYPES[kind])
            if size and size != ALLOWED_VM_SIZE:
                violations.append(f"{address}: rozmiar {size}, dozwolony {ALLOWED_VM_SIZE}")

    if len(vms) > MAX_VMS:
        violations.append(f"Za dużo VM ({len(vms)}, limit {MAX_VMS}): {', '.join(vms)}")
    return violations


def summarize(plan: dict) -> Counter:
    """Liczy zmiany: create, update, delete, replace."""
    counts: Counter = Counter()
    for change in plan.get("resource_changes", []):
        if change.get("mode") != "managed":
            continue
        actions = change["change"]["actions"]
        if set(actions) == {"create", "delete"}:
            counts["replace"] += 1
        elif actions[0] in {"create", "update", "delete"}:
            counts[actions[0]] += 1
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("plan", help="plik z `terraform show -json` albo '-' (stdin)")
    args = parser.parse_args(argv)

    try:
        text = sys.stdin.read() if args.plan == "-" else Path(args.plan).read_text("utf-8")
        plan = json.loads(text)
        if "format_version" not in plan:
            raise ValueError("to nie jest JSON z `terraform show -json`")
    except (OSError, ValueError) as error:
        print(f"Nie mogę odczytać planu: {error}", file=sys.stderr)
        return 2

    counts = summarize(plan)
    print(", ".join(f"{k}: {counts[k]}" for k in ("create", "update", "replace", "delete")))

    violations = find_violations(plan)
    for violation in violations:
        print(f"FAIL  {violation}")
    if violations:
        return 1
    print("OK    plan zgodny z zasadami piaskownicy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
