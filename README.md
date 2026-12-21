# 🐾 PetAgenda

[![Tests](https://github.com/thiagotsepe/petagenda/actions/workflows/tests.yml/badge.svg)](https://github.com/thiagotsepe/petagenda/actions/workflows/tests.yml)

> 🚧 **Work in progress.** This project is being built step by step. Follow the progress below.

**PetAgenda** is a scheduling system for pet grooming services (bath and grooming).

## The problem

I worked for 5 years at a pet shop, where grooming appointments were managed in a paper notebook and over WhatsApp. That often led to **double bookings**, forgotten appointments and no clear view of the day's schedule.

PetAgenda solves this with a simple system where:

- **Customers** register their pets and book an available time slot.
- **Staff** see the day's schedule and update the status of each appointment.

## Features

- User sign-up and login with JWT (customer, employee and manager roles)
- Pet registration (name, species, size, notes); customers only see their own pets
- Services (bath, grooming, nail trimming...) with **price and duration by species and size**
- Appointment booking with one or more services and an employee, which **blocks time slots already taken by that employee**, enforced in the service layer and by a PostgreSQL exclusion constraint (safe under concurrent requests)
- Business hours in the shop's time zone
- **Available time slots** for a pet's services, by employee and day (respecting service duration, existing appointments and business hours)
- Daily schedule for staff
- Appointment status updated by staff, one step at a time: `scheduled` → `in_progress` → `ready` → `delivered`
- Staff can add extra services to an existing appointment (the end time grows and is checked again for conflicts)
- **AI assistant** *(planned)*: customers ask in natural language ("is there a slot tomorrow morning for my dog's bath?") and an LLM agent answers by calling the API through tool use, with the same permissions as the logged-in user

## Tech stack

| Layer | Technologies |
| --- | --- |
| Back-end | Python, FastAPI, Pydantic, SQLAlchemy, Alembic, JWT authentication |
| Database | PostgreSQL |
| Tests and CI | PyTest, GitHub Actions |
| Deployment | Docker, Google Cloud Run (API), Vercel (front-end) |
| Front-end | React, Vite, React Router, Tailwind CSS |
| AI assistant (planned) | LLM API with tool use, called from FastAPI |

## Architecture

```
React (Vercel)  ──HTTP/JSON──▶  FastAPI (Docker on Cloud Run)  ──SQL──▶  PostgreSQL
                                        ▲
                                        │ deploy only if tests pass
Your code (GitHub) ──git push──▶ GitHub Actions (PyTest)
```

## Roadmap

**Week 1: Back-end**
- [x] Project structure and PostgreSQL with Docker Compose
- [x] Database models and migrations (SQLAlchemy + Alembic)
- [x] Sign-up and login with JWT
- [x] Pets and services CRUD
- [x] Appointments with the double-booking rule
- [x] Employee accounts and daily schedule for staff
- [x] Appointment status updates
- [x] Available time slots

**Week 2: Tests, CI and deployment**
- [x] Automated tests with PyTest
- [x] GitHub Actions running tests on every pull request and push to `main`
- [ ] Dockerfile for the API
- [ ] Deployment to Google Cloud Run
- [ ] Continuous deployment when tests pass

**Week 3: Front-end**
- [ ] Login and sign-up screens
- [ ] Pet management
- [ ] Booking screen with available time slots
- [ ] Staff daily schedule
- [ ] Deployment to Vercel with a demo account

**Week 4: AI assistant**
- [ ] Chat endpoint calling an LLM API
- [ ] Agent loop with tool use (pet services, available slots, my appointments), acting as the logged-in user
- [ ] Conversation history, step limit and error handling; tests with a mocked LLM
- [ ] Chat screen in the front-end

## Running locally

*Instructions will be added as the project is built.*

## Author

**Thiago Taroco Sepe**, Junior Software Engineer
[LinkedIn](https://www.linkedin.com/in/thiago-taroco/) · [GitHub](https://github.com/thiagotsepe)
