# Moments & More 🎉
### Celebrations, Beautifully Planned.

Moments & More is an intelligent event planning platform designed to simplify the process of organizing celebrations. From managing guests and optimizing seating arrangements to coordinating gifts and planning surprises, the platform brings essential event planning activities together in one place.

Our goal is to make event planning more organized, collaborative in spirit, and less stressful.

🌐 **Live Application:** https://moments-and-more.vercel.app/  
💻 **GitHub Repository:** https://github.com/Shivani-Ananya/moments-and-more

---

## Problem Statement

Planning celebrations often involves coordinating multiple activities across different platforms and tools.

Event organizers frequently struggle with:
- Managing guest lists and invitations.
- Organizing seating arrangements efficiently.
- Keeping track of gifts and reservations.
- Coordinating surprise activities.
- Managing event information in one place.
- Avoiding manual planning errors and unnecessary complexity.

These fragmented processes make event planning time-consuming and difficult to manage.

## Our Solution

Moments & More provides a centralized event management platform that brings these activities together.

Users can create and manage events, organize guest information, optimize seating arrangements, maintain gift lists, coordinate Secret Santa activities and explore inspiration for upcoming celebrations.

The platform aims to simplify the planning journey, from the initial idea to the final celebration.

---

## Key Features

### 1. Event Management
- Create and manage celebrations.
- Organize event details.
- Maintain event-specific information.
- Manage multiple events from one platform.

### 2. Guest Management
- Maintain guest lists.
- Import guest information using CSV and Excel files.
- Organize guest details for individual events.

### 3. Smart Seating
- Generate optimized seating arrangements.
- Automatically organize guests based on available seating configurations.
- Reduce the effort involved in manual seating allocation.

### 4. Gifts & Surprises
- Create and manage gift lists.
- Track gift reservations.
- Organize Secret Santa activities.
- Plan surprise activities for special occasions.

### 5. Inspiration & Planning
- Explore celebration ideas.
- Maintain inspiration boards.
- Organize ideas for upcoming events.
- Support the planning process with a centralized workspace.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite 6 |
| Backend | Python |
| Database | PostgreSQL |
| Object Storage | MinIO |
| Frontend Hosting | Vercel |
| Backend Hosting | AWS EC2 |
| Deployment Management | Coolify |
| Containerization | Docker, Docker Compose |
| Backend Connectivity | Cloudflare Tunnel |
| Version Control | Git, GitHub |

---

## System Architecture

The application follows a separated frontend and backend deployment architecture.

### Application Flow

1. Users access the Moments & More web application.
2. The React frontend is served through Vercel.
3. API requests are routed to the backend through a Cloudflare Tunnel.
4. The Python backend runs inside a Docker container hosted on AWS EC2.
5. PostgreSQL manages structured application data.
6. MinIO provides object storage for application files and media.

### Architecture Overview

```text
                 USERS
                   |
                   v
          MOMENTS & MORE
           React + Vite
                   |
                   v
                VERCEL
          Frontend Deployment
                   |
                   v
           CLOUDFLARE TUNNEL
             API Connectivity
                   |
                   v
              AWS EC2
              Coolify
                   |
                   v
           PYTHON BACKEND
              REST API
                   |
          +--------+--------+
          |                 |
          v                 v
      PostgreSQL          MinIO
      Database         Object Storage
```

### AWS Implementation

AWS infrastructure is used to host the backend application and its supporting services.

- **Amazon EC2:** Hosts the backend and supporting containerized services.
- **PostgreSQL:** Stores structured application data.
- **MinIO:** Provides S3-compatible object storage.
- **Docker:** Containerizes the application services.
- **Coolify:** Manages application deployment and containers.

The frontend is independently deployed through Vercel.

---

## Project Structure

```text
moments-and-more/
│
├── src/
│   ├── components/
│   ├── pages/
│   ├── assets/
│   └── main.jsx
│
├── backend/
│   ├── server.py
│   ├── data/
│   └── requirements.txt
│
├── public/
│
├── Dockerfile
├── docker-compose.prod.yml
├── package.json
├── package-lock.json
├── vite.config.js
├── .gitignore
└── README.md
```

*The structure above is a simplified overview. Refer to the repository for the complete implementation.*

---

## Local Setup

### Prerequisites

- Node.js
- npm
- Python 3
- Docker Desktop (recommended for supporting services)
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Shivani-Ananya/moments-and-more.git
cd moments-and-more
```

### 2. Frontend Setup

Install dependencies:

```bash
npm install
```

Create a `.env` file in the project root:

```env
VITE_API_URL=http://localhost:8000/api
```

Start the development server:

```bash
npm run dev
```

### 3. Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Configure the required environment variables for the database and object storage.

Start the backend using the project's configured startup command.

### 4. Supporting Services

PostgreSQL and MinIO can be started using the provided Docker Compose configuration, with the required environment variables configured.

**Important:** Never commit `.env` files or production credentials to GitHub.

---

## Deployment

The current deployment uses the following arrangement:

| Component | Deployment |
|---|---|
| Frontend | Vercel |
| Backend | AWS EC2 |
| Container Management | Coolify |
| Database | PostgreSQL container |
| Object Storage | MinIO container |
| API Connectivity | Cloudflare Tunnel |

The backend API is exposed to the frontend through the configured API URL.

The current Cloudflare Quick Tunnel is temporary and requires the tunnel process to remain active. It is not intended as a permanent production connectivity solution.

---

## Future Enhancements

Potential improvements include:

- Persistent production API connectivity.
- Real-time collaborative event planning.
- Automated email and messaging workflows.
- Advanced seating optimization.
- Calendar integrations.
- Event analytics and planning recommendations.
- Improved notification management.
- Enhanced security and authentication.

---

## AI Tools Disclosure

AI-assisted development tools were used during the development process to support coding, debugging, documentation and implementation workflows.

The application architecture, feature integration, deployment configuration and testing were carried out as part of the project development process.

---

## Project Status

**Status:** Deployed – Working Prototype

The frontend and backend are deployed separately, with PostgreSQL and MinIO configured as supporting services on AWS EC2.

---

## Acknowledgement

Built as part of the WeMakeDevs × AWS Winter Hacks 2026 hackathon.

**Moments & More — Because every celebration deserves a beautiful story.**
