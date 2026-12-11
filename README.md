# 🐾 PetAgenda

> 🚧 **Work in progress.** This project is being built step by step. Follow the progress below.

**PetAgenda** is a scheduling system for pet grooming services (bath and grooming).

## The problem

I worked for 5 years at a pet shop, where grooming appointments were managed in a paper notebook and over WhatsApp. That often led to **double bookings**, forgotten appointments and no clear view of the day's schedule.

PetAgenda solves this with a simple system where:

- **Customers** register their pets and book an available time slot.
- **Staff** see the day's schedule and update the status of each appointment.

## Planned features (MVP)

- User sign-up and login (customer and staff roles)
- Pet registration (name, species, size, notes)
- Services with price and duration (bath, grooming, bath + grooming)
- Appointment booking that **blocks time slots already taken**
- Daily schedule for staff, with status: `scheduled` → `in progress` → `ready` → `picked up`

## Tech stack

| Layer | Technologies |
| --- | --- |
| Back-end | Python, FastAPI, Pydantic, SQLAlchemy, Alembic, JWT authentication |
| Database | PostgreSQL |
| Tests and CI | PyTest, GitHub Actions |
| Deployment | Docker, Google Cloud Run (API), Vercel (front-end) |
| Front-end | React, Vite, React Router, Tailwind CSS |

## Architecture

```
React (Vercel)  ──HTTP/JSON──▶  FastAPI (Docker on Cloud Run)  ──SQL──▶  PostgreSQL
                                        ▲
                                        │ deploy only if tests pass
Your code (GitHub) ──git push──▶ GitHub Actions (PyTest)
```

## Roadmap

**Week 1: Back-end**
- [ ] Project structure and PostgreSQL with Docker Compose
- [ ] Database models and migrations (SQLAlchemy + Alembic)
- [ ] Sign-up and login with JWT
- [ ] Pets and services CRUD
- [ ] Appointments with the double-booking rule
- [ ] Daily schedule and status updates for staff

**Week 2: Tests, CI and deployment**
- [ ] Automated tests with PyTest
- [ ] GitHub Actions running tests on every push
- [ ] Dockerfile for the API
- [ ] Deployment to Google Cloud Run
- [ ] Continuous deployment when tests pass

**Week 3: Front-end**
- [ ] Login and sign-up screens
- [ ] Pet management
- [ ] Booking screen with available time slots
- [ ] Staff daily schedule
- [ ] Deployment to Vercel with a demo account

## Running locally

*Instructions will be added as the project is built.*

## Author

**Thiago Taroco Sepe**, Junior Software Engineer
[LinkedIn](https://www.linkedin.com/in/thiago-taroco/) · [GitHub](https://github.com/thiagotsepe)
