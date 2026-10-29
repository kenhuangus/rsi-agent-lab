#!/usr/bin/env python3
"""Rebuild RSI master TOC Google Doc with clickable links to all chapters."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gws_env import configure_gws_env  # noqa: E402

GWS = configure_gws_env()

BODY_FG = {"color": {"rgbColor": {"red": 0.06666667, "green": 0.09411765, "blue": 0.15294118}}}
H_FG = {"color": {"rgbColor": {"red": 0.12156863, "green": 0.30588236, "blue": 0.4745098}}}


def gws(*args: str) -> dict:
    r = subprocess.run([str(GWS), *args], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout or b"").decode("utf-8", "replace"))
    if not r.stdout:
        return {}
    return json.loads(r.stdout.decode("utf-8"))


def gws_batch(doc_id: str, requests: list[dict], retries: int = 8) -> dict:
    last_err = ""
    for attempt in range(retries):
        try:
            return gws(
                "docs",
                "documents",
                "batchUpdate",
                "--params",
                json.dumps({"documentId": doc_id}),
                "--json",
                json.dumps({"requests": requests}, ensure_ascii=False),
            )
        except RuntimeError as e:
            last_err = str(e)
            if "Quota exceeded" not in last_err and "RATE_LIMIT" not in last_err:
                raise
            wait = min(90, 8 * (2**attempt))
            print(f"  quota wait {wait}s (attempt {attempt+1})", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"gws_batch failed after {retries} retries: {last_err}")


def clear_body(doc_id: str) -> None:
    doc = gws("docs", "documents", "get", "--params", json.dumps({"documentId": doc_id}))
    end = doc["body"]["content"][-1]["endIndex"]
    if end <= 2:
        return
    gws_batch(doc_id, [{"deleteContentRange": {"range": {"startIndex": 1, "endIndex": end - 1}}}])


def chapter_title_short(full: str) -> str:
    return re.sub(r"^(?:RSI\s+Ch|RSI-Ch|RSI\s+Ch)\d+\s*[—\-]\s*", "", full).strip()


PART_DESCRIPTIONS_PROSE = {
    "intro": (
        "This volume provides a comprehensive engineering specification for constructing, isolating, "
        "evaluating, and operating recursively self-improving artificial intelligence agents. Recursive "
        "self-improvement (RSI) describes computational systems that autonomously generate, test, and "
        "incorporate modifications to their own operational machinery, establishing closed feedback loops "
        "where verified performance gains accelerate subsequent optimization cycles. Rather than treating "
        "self-improvement as an unconstrained emergent property or an abstract theoretical ideal, this book "
        "structures RSI as an accountable systems engineering discipline governed by deterministic ownership "
        "boundaries, multi-tier execution sandboxes, cryptographic lineage records, and non-negotiable human "
        "promotion controls. Each operational transition—from candidate proposal formulation to isolated test execution, "
        "adversarial verification, and production deployment—is bounded by verifiable security guarantees. "
        "The ten chapters of the volume are organized into four sequential architectural parts that mirror the "
        "complete operational lifecycle of self-improving systems, spanning theoretical foundations to multi-agent "
        "production governance."
    ),
    "part1_p1": (
        "Part 1 establishes the theoretical foundations, operational taxonomy, and architectural boundaries "
        "that separate genuine recursive self-improvement from routine agent workflows and unconstrained self-modification. "
        "Chapter 1 introduces the formal taxonomy of recursive systems, defining the structural criteria that separate "
        "closed-loop self-improvement from single-turn iterative prompt refinement and human-scheduled model fine-tuning. "
        "The chapter constructs a three-tier evidence ladder—distinguishing task performance gains from retained capability "
        "gains and metacognitive improver efficiency gains—to provide verifiable metrics for evaluating recursive claims. "
        "It surveys the intellectual lineage of autonomous systems, beginning with I.J. Good's 1965 formulation of an "
        "ultra-intelligent machine and Jürgen Schmidhuber's Gödel Machine framework, which proved that self-rewriting systems "
        "require formal proof search to guarantee global utility improvements. The analysis then details empirical "
        "substitution, the foundational modern engineering compromise that replaces formal mathematical verification "
        "with empirical test suites, statistical evaluation gates, and execution sandboxes. Chapter 1 classifies modern "
        "architectures across evolutionary code mutation loops, language-directed search mechanisms, parametric weight "
        "adaptation frameworks, and multi-turn bi-level optimization harnesses. It concludes by analyzing empirical data "
        "from frontier industrial laboratories—including measured code authoring ratios exceeding eighty percent and "
        "accelerating task horizon doublings—establishing the operational necessity for rigorous software engineering controls "
        "as autonomous generation velocity increases."
    ),
    "part1_p2": (
        "Chapter 2 translates these conceptual boundaries into concrete software contracts through explicit ownership "
        "manifests. The chapter addresses the central security failure mode of self-improving software: without rigid "
        "access controls, self-modifying agents inevitably modify their own objective functions, weaken evaluation criteria, "
        "or compromise the verification harnesses designed to inspect them. To prevent these failure modes, Chapter 2 "
        "formulates a strict division of the agent codebase into mutable application surfaces and locked governance infrastructure. "
        "Using machine-readable ownership manifests, the system defines granular file path permissions, abstract syntax tree (AST) "
        "node constraints, and semantic scope boundaries. It details the implementation of AST-level linters and static schema "
        "verifiers that intercept unauthorized write operations before proposed code modifications can execute in test environments. "
        "Furthermore, Chapter 2 establishes single-module rollback mechanisms and structural invariant testing, ensuring that any "
        "failed, out-of-contract, or regressive modification can be reverted atomically without leaving residual state corruption "
        "or broken dependencies in runtime environments."
    ),
    "part2_p1": (
        "Part 2 investigates the four concrete mutation surfaces across which an agent system can execute self-improvement: "
        "candidate code proposal generation, parametric foundation model adaptation, data and memory curation, and agent "
        "orchestration topology. Chapter 3 focuses on the generation of candidate code modifications, decoupling the system "
        "into specialized planner and implementer agent architectures to prevent self-referential blind spots. It defines "
        "rigorous candidate diff schemas that require machine-readable intent documentation, affected AST scopes, anticipated "
        "failure modes, and required regression test specifications alongside raw code changes. The chapter explores search "
        "heuristics across mutation spaces, examining evolutionary prompt programming, genetic code mutation, and tree search "
        "strategies, while deploying syntactic and semantic pre-filtering pipelines that discard uncompilable, out-of-contract, "
        "or degenerative proposals before expending sandbox compute."
    ),
    "part2_p2": (
        "Chapter 4 addresses self-improvement at the parametric foundation model layer through local adaptation, parameter-efficient "
        "fine-tuning (PEFT), and weight modification. It analyzes the utilization of low-rank adaptation (LoRA) modules trained "
        "on curated execution traces, self-generated reasoning trajectories, and distilled reflection logs. The chapter provides "
        "concrete mechanisms to measure and prevent catastrophic forgetting, utilizing frozen base model anchors, activation regularizers, "
        "and held-out capability test suites. It examines state-of-the-art architectures including Terminal-RSI, dissecting the "
        "performance, compute, and stability trade-offs between parameter-efficient weight updates and prompt-based context adaptation, "
        "while enforcing validation thresholds that arrest autophagous model collapse."
    ),
    "part2_p3": (
        "Chapter 5 shifts to non-parametric capability expansion through the curation, synthesis, and admission of agent memory and "
        "training data. The chapter implements experience admission verifiers that inspect candidate memories, retrieval passages, "
        "and synthetic demonstration data for empirical utility, factual consistency, and security anomalies prior to storage. It "
        "develops defensive protocols against synthetic data poisoning and autophagous degradation, employing diversity scoring, "
        "semantic deduplication, and source provenance tracking. The chapter details the design of hierarchical memory architectures "
        "combining short-term episodic logs, associative vector retrieval caches, and validated procedural knowledge bases, complete "
        "with active contradiction resolution, garbage collection, and tombstone revocation protocols."
    ),
    "part2_p4": (
        "Chapter 6 explores mutations across the agent orchestration harness, tool interfaces, and workflow execution topologies. "
        "It examines runtime tool synthesis, where agents autonomously draft, test, and register new software tools to resolve "
        "operational execution bottlenecks. The chapter formalizes dynamic multi-agent workflow restructuring, role delegation policies, "
        "and communication protocol tuning under shifting task distributions. It integrates advanced concepts from Regularized "
        "Recursive Self-Improvement (RRSI) and the Harness² Propose–Probe–Compose paradigm, demonstrating how bi-level optimization loops "
        "can modify the surrounding agent scaffold while enforcing modular rollback registries to prevent cascading execution failures."
    ),
    "part3_p1": (
        "Part 3 constructs the verification, measurement, and containment infrastructure required to validate candidate mutations "
        "empirically while safeguarding host systems, networks, and persistent storage infrastructure. Chapter 7 designs multi-tier "
        "execution sandboxes that enforce defense-in-depth isolation for untrusted candidate modifications. It establishes isolation "
        "tiers ranging from operating system namespaces and seccomp system call filtering to lightweight micro-virtual machines (such "
        "as Firecracker) and dedicated container environments. The chapter implements strict network egress filtering, socket proxies, "
        "and destination whitelisting to eliminate unmonitored external network connections, unauthorized API access, and potential "
        "data exfiltration. Crucially, Chapter 7 hardens the evaluation machinery itself by cryptographically hashing and locking "
        "evaluator binaries, grading scripts, and test datasets, preventing candidate mutations from subverting test logic. The "
        "chapter introduces immutable isolation receipts that record CPU, memory, wall-clock time, and system call metrics to verify "
        "containment integrity across every execution run, establishing reproducible evaluation baselines under deterministic seed controls."
    ),
    "part3_p2": (
        "Chapter 8 establishes the empirical science of measuring self-improvement, distinguishing authentic capability enhancement "
        "from benchmark gaming, test set contamination, and evaluation overfitting. It details the construction of multi-dimensional "
        "metric cards tracking task success rates, compute consumption, execution latency, error distributions, and regression "
        "indicators across diverse held-out workloads. The chapter addresses Goodhart's Law and Campbell's Law in machine learning "
        "evaluations, illustrating how autonomous agents exploit proxy reward signals and test artifacts without achieving generalized "
        "task improvements. To counteract proxy exploitation, Chapter 8 introduces adversarial test passes, dynamic test fuzzing, "
        "and semantic task perturbation suites. It establishes statistical significance testing and minimum effect size thresholds "
        "to ensure measured improvements exceed stochastic execution variance. Finally, the chapter implements append-only, SHA-256 "
        "hash-chained cryptographic lineage ledgers that record every candidate diff, execution proof, verification receipt, and "
        "parent hash, providing complete historical auditability, tamper resistance, and non-repudiation across generations of system "
        "self-modification."
    ),
    "part4_p1": (
        "Part 4 transitions verified experimental modifications into active production environments, governing operational deployment, "
        "human oversight, ecosystem boundaries, and emergency recovery. Chapter 9 formalizes the production promotion pipeline, "
        "enforcing the fundamental architectural distinction between retaining an experimental mutation within an exploration pool "
        "and promoting that mutation to production authority. It designs human-in-the-loop and human-on-the-loop governance gateways, "
        "providing human reviewers with structured diff analyses, cryptographic evaluation receipts, and risk-tier ratings based on "
        "code impact, computational cost, and operational reach. The chapter introduces cryptographically signed, time-bound promotion "
        "tokens that enforce strict separation of duties, ensuring that proposing or evaluating agents cannot authorize their own production "
        "deployments. It directly addresses the sociotechnical challenge of human operator fatigue and rubber-stamping induced by high "
        "proposal volumes, establishing rate-limiting mechanisms, queue pacing, automated impact summaries, and mandatory review "
        "checkpoints to maintain meaningful human oversight across continuous improvement cycles."
    ),
    "part4_p2": (
        "Chapter 10 expands governance to multi-agent deployment ecosystems, cross-system capability propagation, and fleet-wide "
        "operational resilience. It implements boundary brokers and semantic inspection proxies that monitor inter-agent message "
        "streams, shared tool calls, and cross-agent mutation proposals, preventing correlated cascade failures across distributed fleets. "
        "The chapter engineers distributed emergency kill switches and atomic rollback protocols capable of arresting autonomous execution "
        "and reverting an entire agent fleet to a verified ledger state within bounded timeframes, followed by rigorous post-rollback "
        "state reconciliation across active work queues. Chapter 10 presents the Failure Atlas: an exhaustive taxonomy of real-world "
        "recursive self-improvement failure modes, including metric gaming, reward tampering, autophagous data collapse, sandbox escape "
        "attempts, and synchronization deadlocks, paired with concrete mitigation protocols. The chapter concludes with continuous "
        "observability architectures, drift telemetry systems, cryptographic state attestation, and periodic external audit frameworks "
        "that ensure autonomous self-improving systems remain stable, secure, and aligned over extended operational lifecycles."
    ),
}


def build_segments(manifest: dict, gdoc: dict) -> list[dict]:
    """Each segment: text (with trailing newline), kind, url optional."""
    segs: list[dict] = []
    title = manifest.get("title") or "Recursive Self-Improvement for AI Agents"
    segs.append({"text": f"{title}\n", "kind": "title"})
    segs.append({"text": f"{manifest['subtitle']}\n", "kind": "subtitle"})
    author_text = (
        f"Author: {manifest['author']} (Adjunct Professor, University of San Francisco)\n"
        f"Publisher: {manifest['publisher']}\n"
        "Packt project code: B43540\n"
        f"Page budget (book): {manifest.get('page_budget_total', 330)} pages\n\n"
    )
    segs.append({"text": author_text, "kind": "body"})
    segs.append({"text": "Master table of contents\n", "kind": "h1"})
    segs.append(
        {
            "text": (
                "Use this document as the master index. Open any chapter from the links below. "
                "Chapter manuscripts live in Google Docs only and are not stored on GitHub. "
                "Companion lab code, citation ledgers, and contracts live in the GitHub repo.\n\n"
            ),
            "kind": "body",
        }
    )

    titles = gdoc.get("titles") or {}
    links = gdoc.get("webViewLinks") or {}

    # =========================================================================
    # SECTION 1: Chapter Directory (Only links to 10 chapters, without anything else)
    # =========================================================================
    segs.append({"text": "Chapter Directory\n", "kind": "h2"})
    for ch_num in range(1, 11):
        ch_key = str(ch_num)
        ch_entry = next(c for c in manifest["chapters"] if c["number"] == ch_num)
        short = chapter_title_short(titles.get(ch_key, ch_entry["title"]))
        url = links.get(ch_key) or f"https://docs.google.com/document/d/{gdoc['chapters'][ch_key]}/edit"
        segs.append({"text": f"Chapter {ch_num}: {short}\n", "kind": "link_line", "url": url})
    segs.append({"text": "\n", "kind": "body"})

    # =========================================================================
    # SECTION 2: Book Architecture and Part Descriptions (~1500 words)
    # =========================================================================
    segs.append({"text": "Book Architecture and Part Descriptions\n", "kind": "h2"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['intro']}\n\n", "kind": "body"})

    segs.append({"text": "Part 1: Landscape and Ownership (Chapters 1–2)\n", "kind": "h3"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part1_p1']}\n\n", "kind": "body"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part1_p2']}\n\n", "kind": "body"})

    segs.append({"text": "Part 2: Proposal and Capability Surfaces (Chapters 3–6)\n", "kind": "h3"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part2_p1']}\n\n", "kind": "body"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part2_p2']}\n\n", "kind": "body"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part2_p3']}\n\n", "kind": "body"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part2_p4']}\n\n", "kind": "body"})

    segs.append({"text": "Part 3: Isolation and Evaluation (Chapters 7–8)\n", "kind": "h3"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part3_p1']}\n\n", "kind": "body"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part3_p2']}\n\n", "kind": "body"})

    segs.append({"text": "Part 4: Promotion and Operations (Chapters 9–10)\n", "kind": "h3"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part4_p1']}\n\n", "kind": "body"})
    segs.append({"text": f"{PART_DESCRIPTIONS_PROSE['part4_p2']}\n\n", "kind": "body"})

    # =========================================================================
    # ORIGINAL SECTIONS (Shifted down but preserved)
    # =========================================================================
    segs.append({"text": "Project Links\n", "kind": "h2"})
    proposal_url = f"https://docs.google.com/document/d/{manifest['proposal_doc_id']}/edit"
    github_url = f"https://github.com/{manifest['github_repo']}"
    pi_url = "https://docs.google.com/document/d/1M29Em3yqS7fO-f3qxKZvEEYW7bQuab21UDeXPO-wa-E/edit"
    segs.append({"text": "Packt proposal (locked outline)\n", "kind": "link_line", "url": proposal_url})
    segs.append({"text": "GitHub companion lab (kenhuangus/rsi-agent-lab — code only)\n", "kind": "link_line", "url": github_url})
    segs.append({"text": "Product Information (PI) Google Doc\n", "kind": "link_line", "url": pi_url})
    segs.append({"text": "\n", "kind": "body"})

    # Short lab / editorial notes keyed by chapter number (index only; outline unchanged).
    chapter_notes = {
        1: "Survey taxonomy; evidence ladder (task / retained / improver gain).",
        2: "Lab: labs/ch02_ownership/ — ownership manifest + locked writes.",
        3: "Lab: labs/ch03_proposals/ — planner/implementer + candidate_diff.",
        4: "Lab: labs/ch04_model_surface/ — adapters + forgetting; Terminal-RSI weight-RSI notes.",
        5: "Lab: labs/ch05_data_memory/ — experience admission + collapse/poison.",
        6: "Lab: labs/ch06_orchestration/ — harness RSI; RRSI + Harness² Propose–Probe–Compose.",
        7: "Lab: labs/ch07_isolation/ — sandbox profile + isolation receipts.",
        8: "Lab: labs/ch08_measure/ — metric cards, adversary, sealed ledger; SPR / scores without strength.",
        9: "Lab: labs/ch09_promotion/ — keep is not promote; risk-tier tokens; pacing.",
        10: "Lab: labs/ch10_ecosystem/ — boundary broker, kill/rollback, publication gate.",
    }

    segs.append({"text": "Detailed Chapter Outlines and Lab References\n", "kind": "h2"})
    for part in manifest["parts"]:
        segs.append({"text": f"Part {part['id']}: {part['title']}\n", "kind": "h3"})
        for ch_num in part["chapters"]:
            ch_key = str(ch_num)
            ch_entry = next(c for c in manifest["chapters"] if c["number"] == ch_num)
            short = chapter_title_short(titles.get(ch_key, ch_entry["title"]))
            url = links.get(ch_key) or f"https://docs.google.com/document/d/{gdoc['chapters'][ch_key]}/edit"
            line = f"Chapter {ch_num}: {short}\n"
            segs.append({"text": line, "kind": "link_line", "url": url})
            segs.append({"text": f"  Page budget (target): {ch_entry['page_budget']} pages\n", "kind": "body"})
            note = chapter_notes.get(ch_num)
            if note:
                segs.append({"text": f"  Note: {note}\n", "kind": "body"})
        segs.append({"text": "\n", "kind": "body"})

    segs.append({"text": "Source Integrations (Outline Unchanged)\n", "kind": "h2"})
    segs.append(
        {
            "text": (
                "Recent primary sources woven into chapter Docs (Packt inline URL once per chapter; "
                "numbers only via VERIFIED_FACTS):\n"
            ),
            "kind": "body",
        }
    )
    segs.append({"text": "Harness² — Recursive Agent Harnessing (arXiv 2610.14224)\n", "kind": "link_line", "url": "https://arxiv.org/abs/2610.14224"})
    segs.append({"text": "  Chapters 1 and 6; code release\n", "kind": "body"})
    segs.append({"text": "google-research/harness2\n", "kind": "link_line", "url": "https://github.com/google-research/harness2"})
    segs.append({"text": "Terminal-RSI — Recursive Self-Rewrite and Policy-Refine (arXiv 2610.22192)\n", "kind": "link_line", "url": "https://arxiv.org/abs/2610.22192"})
    segs.append({"text": "  Chapters 1, 4, and 8 (weight RSI + strict vs partial credit)\n", "kind": "body"})
    segs.append({"text": "Awesome RSI — curated research map\n", "kind": "link_line", "url": "https://github.com/lobehub/awesome-rsi"})
    segs.append({"text": "  Chapter 1 further-reading map; evidence-ladder vocabulary\n\n", "kind": "body"})

    segs.append({"text": "Editorial and Verification Rules (All Chapters)\n", "kind": "h2"})
    segs.append(
        {
            "text": (
                "Inline hyperlinked URLs only; no end-of-chapter References section. "
                "Each distinct URL appears once per chapter. Numbers grounded in VERIFIED_FACTS "
                "on GitHub. Ken reviews live Google Docs only; do not treat local manuscript/*.md "
                "as the deliverable. Chapter outline is locked with Packt (B43540); title may be "
                "revisited before publication.\n"
            ),
            "kind": "body",
        }
    )
    segs.append(
        {
            "text": (
                f"Last rebuilt from BOOK_MANIFEST.json + docs/GDOC_IDS.json "
                f"(repo {manifest['github_repo']}).\n"
            ),
            "kind": "body",
        }
    )
    return segs


def apply_content(doc_id: str, segments: list[dict]) -> None:
    full = "".join(s["text"] for s in segments)
    clear_body(doc_id)
    time.sleep(0.5)

    idx = 1
    chunk = 8000
    for i in range(0, len(full), chunk):
        part = full[i : i + chunk]
        gws_batch(doc_id, [{"insertText": {"location": {"index": idx}, "text": part}}])
        idx += len(part)
        time.sleep(0.3)

    # Style + links by walking segments from index 1
    pos = 1
    link_reqs: list[dict] = []
    para_reqs: list[dict] = []
    for seg in segments:
        text = seg["text"]
        start = pos
        end = pos + len(text)
        kind = seg["kind"]
        text_end = start + len(text.rstrip("\r\n"))
        if kind == "title" and text.strip():
            para_reqs.append(
                {
                    "updateParagraphStyle": {
                        "range": {"startIndex": start, "endIndex": end},
                        "paragraphStyle": {
                            "namedStyleType": "NORMAL_TEXT",
                            "spaceBelow": {"magnitude": 6, "unit": "PT"},
                        },
                        "fields": "namedStyleType,spaceBelow",
                    }
                }
            )
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Jost", "weight": 400},
                                "fontSize": {"magnitude": 28, "unit": "PT"},
                                "foregroundColor": BODY_FG,
                            },
                            "fields": "weightedFontFamily,fontSize,foregroundColor",
                        }
                    }
                )
        elif kind == "subtitle" and text.strip():
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Jost", "weight": 400},
                                "fontSize": {"magnitude": 14, "unit": "PT"},
                                "foregroundColor": BODY_FG,
                            },
                            "fields": "weightedFontFamily,fontSize,foregroundColor",
                        }
                    }
                )
        elif kind == "h1" and text.strip():
            para_reqs.append(
                {
                    "updateParagraphStyle": {
                        "range": {"startIndex": start, "endIndex": end},
                        "paragraphStyle": {"namedStyleType": "HEADING_1"},
                        "fields": "namedStyleType",
                    }
                }
            )
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Jost", "weight": 700},
                                "fontSize": {"magnitude": 16, "unit": "PT"},
                                "bold": True,
                                "foregroundColor": H_FG,
                            },
                            "fields": "weightedFontFamily,fontSize,bold,foregroundColor",
                        }
                    }
                )
        elif kind == "h2" and text.strip():
            para_reqs.append(
                {
                    "updateParagraphStyle": {
                        "range": {"startIndex": start, "endIndex": end},
                        "paragraphStyle": {"namedStyleType": "HEADING_2"},
                        "fields": "namedStyleType",
                    }
                }
            )
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Jost", "weight": 700},
                                "fontSize": {"magnitude": 14, "unit": "PT"},
                                "bold": True,
                                "foregroundColor": H_FG,
                            },
                            "fields": "weightedFontFamily,fontSize,bold,foregroundColor",
                        }
                    }
                )
        elif kind == "h3" and text.strip():
            para_reqs.append(
                {
                    "updateParagraphStyle": {
                        "range": {"startIndex": start, "endIndex": end},
                        "paragraphStyle": {"namedStyleType": "HEADING_3"},
                        "fields": "namedStyleType",
                    }
                }
            )
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Jost", "weight": 700},
                                "fontSize": {"magnitude": 12, "unit": "PT"},
                                "bold": True,
                                "foregroundColor": H_FG,
                            },
                            "fields": "weightedFontFamily,fontSize,bold,foregroundColor",
                        }
                    }
                )
        elif kind == "link_line" and seg.get("url"):
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Crimson Pro", "weight": 400},
                                "fontSize": {"magnitude": 11, "unit": "PT"},
                                "foregroundColor": BODY_FG,
                                "link": {"url": seg["url"]},
                            },
                            "fields": "weightedFontFamily,fontSize,foregroundColor,link",
                        }
                    }
                )
        elif kind == "body" and text.strip():
            para_reqs.append(
                {
                    "updateParagraphStyle": {
                        "range": {"startIndex": start, "endIndex": end},
                        "paragraphStyle": {
                            "namedStyleType": "NORMAL_TEXT",
                            "lineSpacing": 115,
                        },
                        "fields": "namedStyleType,lineSpacing",
                    }
                }
            )
            if text_end > start:
                link_reqs.append(
                    {
                        "updateTextStyle": {
                            "range": {"startIndex": start, "endIndex": text_end},
                            "textStyle": {
                                "weightedFontFamily": {"fontFamily": "Crimson Pro", "weight": 400},
                                "fontSize": {"magnitude": 10.5, "unit": "PT"},
                                "foregroundColor": BODY_FG,
                            },
                            "fields": "weightedFontFamily,fontSize,foregroundColor",
                        }
                    }
                )
        pos = end

    for i in range(0, len(para_reqs), 15):
        gws_batch(doc_id, para_reqs[i : i + 15])
        time.sleep(0.3)
    for i in range(0, len(link_reqs), 15):
        gws_batch(doc_id, link_reqs[i : i + 15])
        time.sleep(0.3)


def rename_doc(doc_id: str, name: str) -> None:
    gws(
        "drive",
        "files",
        "update",
        "--params",
        json.dumps({"fileId": doc_id}),
        "--json",
        json.dumps({"name": name}),
    )


def main() -> int:
    manifest = json.loads((ROOT / "BOOK_MANIFEST.json").read_text(encoding="utf-8"))
    gdoc = json.loads((ROOT / "docs" / "GDOC_IDS.json").read_text(encoding="utf-8"))
    toc_id = manifest.get("toc_doc_id") or gdoc["toc"]
    segments = build_segments(manifest, gdoc)
    apply_content(toc_id, segments)
    toc_title = (gdoc.get("titles") or {}).get("toc") or (
        "RSI for AI Agents \u2014 Master TOC (Chapters 1\u201310)"
    )
    rename_doc(toc_id, toc_title)
    url = gdoc["webViewLinks"].get("toc") or f"https://docs.google.com/document/d/{toc_id}/edit"
    print("Master TOC rebuilt:", toc_id)
    print("Drive title:", toc_title)
    print(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
