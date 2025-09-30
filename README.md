This project is a simple Telegram bot built with Python that allows you to manage a personal to-do list and receive time-based reminders. The bot uses the pyTelegramBotAPI (telebot library) and stores tasks in a local text file (task.txt). Each task has a description, a completion status (done or not done), and a reminder time in HH:MM format.

The bot supports the following features: you can add new tasks with a description and reminder time, delete tasks by text or number, mark tasks as completed, and view all tasks with their status and reminder time. The bot also runs a background reminder system that checks every minute and sends a notification at the scheduled time. Only predefined users can access the bot, which ensures basic access control.

The file structure includes tgbot.py, which is the main bot script, and task.txt, which stores the tasks. A task in the file looks like this: "Get up in the morning : True : 08:00".

The bot understands several commands. "Hello" shows a greeting and your current task list. "/help" displays all available commands. "Add" allows you to add a new task. "Delete" removes a task. "Cancel" marks a task as completed. "Show" displays the entire task list.

To install and run the bot, first install the dependency pyTelegramBotAPI with "pip install pyTelegramBotAPI". Then replace the placeholder in tgbot.py with your Telegram Bot API token and add your Telegram user ID to the ALLOWED_USERS list. After that, run the bot with "python tgbot.py".

When started, the bot loads existing tasks from task.txt. A background thread checks the current time every minute. If a task is scheduled for the current time and is not yet completed, the bot sends a reminder message. All changes such as adding, deleting, and marking tasks are saved to task.txt.

For example, if the user types "Add", the bot asks for the task text. The user enters "Water the plants". The bot then asks for the time. The user enters "09:30". The bot confirms by saying "Task 'Water the plants' added on 09:30". At 09:30 the bot automatically sends a message "Reminder: Water the plants | Time: 09:30".
