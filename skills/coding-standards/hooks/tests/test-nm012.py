#!/usr/bin/env python3
"""NM-012 regression test: python3 hooks/tests/test-nm012.py"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import Case, report  # noqa: E402

TS_HOOK = "block-ts-violations.py"

CASES: list[Case] = [
    Case("function declaration", TS_HOOK, "/t/a.ts",
         "export function shippingCostFor(parcel: number) {\n  return parcel\n}\n",
         block=True, rule="NM-012"),
    Case("arrow function constant", TS_HOOK, "/t/b.ts",
         "export const findCustomerBy = (email: string) => email\n",
         block=True, rule="NM-012"),
    Case("class method", TS_HOOK, "/t/c.ts",
         "export class Converter {\n  convertTo(amount: number) {\n    return amount\n  }\n}\n",
         block=True, rule="NM-012"),
    Case("interface method signature", TS_HOOK, "/t/d.ts",
         "export interface Lookup {\n  discountOf(order: number): number\n}\n",
         block=True, rule="NM-012"),
    Case("test helper ending in Of", TS_HOOK, "/t/__tests__/e.test.ts",
         "function linesOf(messages: string[]): string[] {\n  return messages\n}\n",
         block=True, rule="NM-012"),
    Case("snake case function", TS_HOOK, "/t/f.ts",
         "export function shipping_cost_for(parcel: number) {\n  return parcel\n}\n",
         block=True, rule="NM-012"),
    Case("arrow function class field", TS_HOOK, "/t/g.ts",
         "export class Orders {\n  totalOf = (order: number) => order\n}\n",
         block=True, rule="NM-012"),
    Case("arrow function class field in javascript", TS_HOOK, "/t/g.js",
         "export class Orders {\n  totalOf = (order) => order\n}\n",
         block=True, rule="NM-012"),
    Case("method named like a time field still blocks", TS_HOOK, "/t/h.ts",
         "export class Post {\n  publishedAt(when: number) {\n    return when\n  }\n}\n",
         block=True, rule="NM-012"),
    Case("plain javascript function", TS_HOOK, "/t/i.js",
         "export function groupBy(items) {\n  return items\n}\n",
         block=True, rule="NM-012"),

    Case("established data fields pass", TS_HOOK, "/t/p.ts",
         "export interface Row {\n  createdBy: string\n  assignedTo: string\n  dateFrom: Date\n  replyTo: string\n}\n",
         block=False),
    Case("data parameters and constants pass", TS_HOOK, "/t/q.ts",
         "export function list(sortBy: string, startAt: number) {\n  return [sortBy, startAt]\n}\n"
         "export const STATUS_BY = new Map<string, number>()\n",
         block=False),
    Case("type alias passes", TS_HOOK, "/t/r.ts",
         "export type SortBy = 'name' | 'date'\n",
         block=False),
    Case("getter names data and passes", TS_HOOK, "/t/s.ts",
         "export class Audit {\n  get createdBy() {\n    return 'system'\n  }\n}\n",
         block=False),
    Case("nativescript page events pass", TS_HOOK, "/t/u.ts",
         "export function onNavigatingTo(args: NavigatedData) {\n  return args\n}\n"
         "export function navigatedFrom(args: NavigatedData) {\n  return args\n}\n",
         block=False),
    Case("a name that only resembles a page event blocks", TS_HOOK, "/t/v.ts",
         "export function navigateTo(page: string) {\n  return page\n}\n",
         block=True, rule="NM-012"),
    Case("time fields and variables pass", TS_HOOK, "/t/j.ts",
         "export type Scan = {\n  startedAt: Date\n  expiresAt: Date\n  sentAt: Date\n}\n"
         "let lastPublishedAt = new Date()\n",
         block=False),
    Case("validity window and protocol field pass", TS_HOOK, "/t/k.ts",
         "export interface Message {\n  validFrom: Date\n  effectiveFrom: Date\n  inReplyTo: string\n}\n"
         "const forwardedFor = request.headers.get('x-forwarded-for')\n",
         block=False),
    Case("phrasal particles pass", TS_HOOK, "/t/l.ts",
         "export function signIn(email: string) {\n  return email\n}\n"
         "export const isLoggedIn = true\nexport type AddOn = { price: number }\n",
         block=False),
    Case("words that merely end in the letters pass", TS_HOOK, "/t/m.ts",
         "export function login(user: string) {\n  return user\n}\n"
         "const plugin = 1\nconst Boston = 2\nconst photo = 3\nconst dataset = 4\n",
         block=False),
    Case("calls to names declared elsewhere pass", TS_HOOK, "/t/n.ts",
         "import { indexOf } from './x'\nexport const position = indexOf([1], 1)\n"
         "expect(position).toBeInstanceOf(Number)\n",
         block=False),
    Case("destructured names are not declarations here", TS_HOOK, "/t/o.ts",
         "const { toBe } = matchers\n",
         block=False),
]


if __name__ == "__main__":
    sys.exit(report("nm012", CASES))
