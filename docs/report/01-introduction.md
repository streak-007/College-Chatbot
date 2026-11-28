# Chapter 1 — Introduction

## 1.1 Background & Motivation
Jain College of Engineering and Technology (JCET), Hubballi (established 2017, affiliated to VTU Belagavi, approved by AICTE) serves prospective and current students across B.E. (CSE, AI&ML, ECE, ME, Civil) and MBA programs. Routine questions about admission codes (`E265`, `E194`, `B036`), library hours (`8:30 AM to 6:00 PM`), and office contacts (`0836-2002117`, `contactus@jcethbl.edu.in`) are currently answered manually by office staff or scattered across static website pages.

## 1.2 Problem Statement
Design and build a fast, accessible, ₹0-cost web FAQ chatbot for JCET Hubballi that:
1. Answers **only** from a human-verified, provenance-tracked knowledge base (`data/faq_seed.json` / Supabase `faqs`).
2. Refuses to guess unpublished information (fees, hostel rules, attendance) and instead directs users to verified office contacts.
3. Protects student privacy (PII redaction, salted HMAC-SHA256 IP hashing, `<= 30`-day log retention) and enforces strict security controls.

## 1.3 Objectives & Scope
- **In Scope:** Single-turn English FAQ retrieval, typo-tolerant lexical matching, optional flag-gated Gemini semantic search and grounded composition, admin console (`/admin/`), daily retention cron, and full automated verification (`scripts/verify.py`).
- **Out of Scope (Current Release):** Multi-turn conversational memory, Kannada/Hinglish (`E1`), and live student ERP/grade lookups.
