"""Run one silent Coworker take from a JSON step list and record the built-in screen.

Usage:
  HOST_MARK=<host substring> START_URL=<record or setup URL> OUT_DIR=<raw folder> \\
    uv run --with playwright python coworker_take.py <name> <steps.json> <max_seconds> [rules.json]

Steps (JSON list of lists):
  ["wait", seconds]
  ["hover_search"]                          hover the global search bar
  ["click_ask"]                             click Ask in the header (opens the Coworker page)
  ["ask", prompt]                           Ask from the header, type, send, follow, review
  ["new", prompt]                           New chat, then as "ask"
  ["follow", prompt]                        follow-up in the same chat
  ["confirm", prompt_for_review]            click Confirm on a proposal card if present
  ["delegate_first", prompt, yes?]          first message to a delegated agent ("Use <AGENT> to ...")
  ["delegate", prompt, yes?]                follow-up to the delegated agent
  ["click_text", selector, regex, wait]     click a visible element by text (Recents item, Skills, New)
  ["hover_text", selector, regex, seconds]
  ["type_send", prompt]                     type into the composer and send (skills chat)
  ["review_from", text]                     scroll from a message to the end (reopened history)
  ["scroll_to_text", regex, seconds, "top"?]  read-only walkthrough (Setup)
  ["prescroll", regex]                      first step only: scroll before the recorder starts
  ["hover_composer"]

rules.json: [[regex_in_agent_reply, answer], ...] for the delegated agent's clarifying questions,
for example [["Which one is the right account", "The first one, <ACCOUNT> in <CITY>"]].
Set NO_RESET=1 to continue in the current chat.
"""
import json
import os
import subprocess
import sys
import time

from coworker_driver import Coworker, start_recording, wait_recording


def main() -> None:
    name, steps_file, secs = sys.argv[1], sys.argv[2], int(sys.argv[3])
    rules = [tuple(r) for r in json.load(open(sys.argv[4]))] if len(sys.argv) > 4 else []
    steps = json.load(open(steps_file))
    out_dir = os.environ["OUT_DIR"]
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{name}-{time.strftime('%H%M%S')}.mov")

    d = Coworker()
    d.place_on_builtin()
    if not os.environ.get("NO_RESET"):
        d.reset(os.environ["START_URL"])
    d.assert_on_builtin()
    if steps and steps[0][0] == "prescroll":
        el = d.find("h1,h2,h3,span,div", "^\\s*" + steps[0][1])
        el.evaluate("e=>e.scrollIntoView({block:'start'})")
        time.sleep(2)
        steps = steps[1:]

    caf = subprocess.Popen(["caffeinate", "-dimsu", "-t", str(secs + 120)])
    log = []
    pr = start_recording(out, secs)
    try:
        time.sleep(2)
        for s in steps:
            k = s[0]
            if k == "wait":
                time.sleep(s[1])
            elif k == "hover_search":
                d.hover(d.find("button", r"^\s*Search"), 2)
            elif k == "click_ask":
                d.click_ask()
            elif k == "ask":
                log.append(("ask", s[1][:40], d.ask_new(s[1])))
            elif k == "new":
                log.append(("new", s[1][:40], d.ask_new(s[1], from_header=False)))
            elif k == "follow":
                log.append(("follow", s[1][:40], d.follow_up(s[1])))
            elif k == "confirm":
                log.append(("confirm", d.confirm() or "NO_CONFIRM_BUTTON"))
            elif k in ("delegate_first", "delegate"):
                d.delegate_turn(s[1], rules, first=(k == "delegate_first"), yes=s[2] if len(s) > 2 else True)
                log.append((k, s[1][:40]))
            elif k == "click_text":
                el = d.find(s[1], s[2], last=True)
                if el:
                    d.hover(el, 1.2)
                    d.click(el, 0.3)
                    time.sleep(s[3] if len(s) > 3 else 5)
                else:
                    log.append(("click_missing", s[2]))
            elif k == "hover_text":
                el = d.find(s[1], s[2])
                if el:
                    d.hover(el, s[3] if len(s) > 3 else 2)
                else:
                    log.append(("hover_missing", s[2]))
            elif k == "type_send":
                log.append(("type_send", s[1][:40], d.follow_up(s[1])))
            elif k == "review_from":
                time.sleep(2)
                d.review(s[1], step=130, pause=0.8)
            elif k == "scroll_to_text":
                el = d.find("h1,h2,h3,h4,span,div,a,th,button,p", "^\\s*" + s[1])
                if not el:
                    log.append(("scroll_missing", s[1]))
                    continue
                block = "start" if len(s) > 3 and s[3] == "top" else "center"
                el.evaluate(f"e=>e.scrollIntoView({{block:'{block}',behavior:'smooth'}})")
                time.sleep(1.8)
                d.hover(el, s[2] if len(s) > 2 else 3)
            elif k == "hover_composer":
                d.hover(d.composer(), 2)
    finally:
        time.sleep(2)
        wait_recording(pr)
        caf.terminate()
    print(json.dumps({"file": out, "log": log}))


if __name__ == "__main__":
    main()
