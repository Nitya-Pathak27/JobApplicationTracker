
import os
import mysql.connector

from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from zoneinfo import ZoneInfo

from __init__ import app
from utils import send_deadline_reminder_email

load_dotenv()


def send_deadline_reminders():

    connection = None
    cursor = None

    try:
        with app.app_context():

            # Create an independent database connection
            connection = mysql.connector.connect(
                host=os.getenv("DB_HOST"),
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"),
                database=os.getenv("DB_NAME")
            )

            cursor = connection.cursor()

            # Find applications with deadlines exactly 2 days away
            query = """
                SELECT
                    applications.id,
                    applications.company,
                    applications.position,
                    applications.deadline,
                    users.email
                FROM applications
                JOIN users
                ON applications.user_id = users.id
                WHERE applications.deadline = DATE_ADD(CURDATE(), INTERVAL 2 DAY)
                AND applications.status IN ('applied', 'interview_scheduled')
                AND applications.deadline_email_sent = FALSE
            """

            cursor.execute(query)
            applications = cursor.fetchall()

            for application in applications:

                application_id, company, position, deadline, email = application

                try:
                    # Send email
                    send_deadline_reminder_email(
                        company,
                        position,
                        deadline,
                        email
                    )

                    # Mark reminder as sent
                    update_query = """
                        UPDATE applications
                        SET deadline_email_sent = TRUE
                        WHERE id = %s
                    """

                    cursor.execute(update_query, (application_id,))
                    connection.commit()

                    print(f"Reminder sent to {email} for {company}")

                except Exception as error:
                    print(f"Failed to send reminder for {company}: {error}")
                    connection.rollback()

    except Exception as error:
        print(f"Scheduler error: {error}")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Configure scheduler for Indian Standard Time
scheduler = BackgroundScheduler(
    timezone=ZoneInfo("Asia/Kolkata")
)


def start_scheduler():

    if not scheduler.running:

        scheduler.add_job(
            send_deadline_reminders,
            trigger="cron",
            hour=9,
            minute=0,
            id="deadline_email_reminders",
            replace_existing=True,
            max_instances=1,
            coalesce=True
        )

        scheduler.start()
        print("Deadline email scheduler started!")
