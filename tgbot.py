import telebot
import time as t
import threading
from datetime import time as dt_time, datetime

bot = telebot.TeleBot('XXXXXXXXXXXXXXXXXXXXXXX') //key

ALLOWED_USERS = [XXXXXXXXXXXXXXXX]  #  user_id
listTODO = []
user_state = {}
FILE_NAME = "task.txt"


# ---------------- FUNCTIONS AND CLASSES ----------------
class Action:
    def __init__(self, sentence: str, time_obj: dt_time, flag: bool = False):
        self.sentence = sentence
        self.flag = flag
        self.time = time_obj

    def serialize(self) -> str:
        # String format in the file: <task text> : <True/False> : HH:MM
        return f"{self.sentence} : {self.flag} : {self.time.strftime('%H:%M')}"

    @staticmethod
    def parse_line(line: str):
        # Split the string into only 3 parts
        parts = line.strip().rsplit(":", 2)
        if len(parts) != 3:
            raise ValueError("Invalid format")

        sentence = parts[0].strip()
        flag_str = parts[1].strip()
        time_str = parts[2].strip()

        flag = flag_str.lower() in ("true", "1", "yes", "да")

        # Support for “08:00” and “0800” formats
        if ":" in time_str:
            hours, minutes = map(int, time_str.split(":"))
        else:
            # The string must be exactly 4 characters long (HHMM).
            if len(time_str) != 4 or not time_str.isdigit():
                raise ValueError("Invalid time format, expected HHMM")
            hours, minutes = int(time_str[:2]), int(time_str[2:])

        return Action(sentence, dt_time(hours, minutes), flag)





# ---------- Working with the file ----------
def load_tasks():
    “”“Loads tasks from the file into listTODO at startup.”“”
    listTODO.clear()
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    action = Action.parse_line(line)
                    listTODO.append(action)
                except Exception as e:
                    print(f"Unable to parse the string '{line.strip()}': {e}")
    except FileNotFoundError:
        # if the file does not exist, create an empty one
        open(FILE_NAME, "a", encoding="utf-8").close()


def save_all_tasks():
    """Completely overwrites the file with the current state of the task list."""
    with open(FILE_NAME, "w", encoding="utf-8") as f:
        for task in listTODO:
            f.write(task.serialize() + "\n")


def append_task_to_file(task: Action):
    """Adds one task to the end of the file (when adding a new task)."""
    with open(FILE_NAME, "a", encoding="utf-8") as f:
        f.write(task.serialize() + "\n")


# ---------- List operations ----------
def addList(todo_list, sentence, time_obj):
    """Adds a task to memory and writes it to a file. Returns True if added."""
    sentence_norm = sentence.strip()
    # protection against duplicates (according to the task text, case-insensitive)
    if any(item.sentence.strip().lower() == sentence_norm.lower() for item in todo_list):
        return False
    action = Action(sentence_norm, time_obj, False)
    todo_list.append(action)
    append_task_to_file(action)
    return True


def delList(todo_list, sentence):
    """
    Removes all tasks containing the text sentence from memory.
    If such lines exist in the file, removes them from the file (rewrites the file without them).
    Returns the number of records removed from memory.
    """
    sentence_norm = sentence.strip().lower()
    removed_count = 0
    for item in todo_list[:]:
        if item.sentence.strip().lower() == sentence_norm:
            todo_list.remove(item)
            removed_count += 1

    if removed_count > 0:
        # Delete the corresponding lines from the file (clean overwrite from memory)
        save_all_tasks()
    else:
        # If there was nothing in memory, but the user requested deletion —
        # check the file and delete the line in it, if it was there.
        try:
            with open(FILE_NAME, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except FileNotFoundError:
            lines = []

        new_lines = []
        found_in_file = False
        for line in lines:
            try:
                s = Action.parse_line(line).sentence.strip().lower()
            except Exception:
                # if it doesn't parse, skip the string change
                new_lines.append(line)
                continue
            if s == sentence_norm:
                found_in_file = True
                # skip (delete) this line
            else:
                new_lines.append(line)
        if found_in_file:
            with open(FILE_NAME, "w", encoding="utf-8") as f:
                f.writelines(new_lines)
    return removed_count


def doneList(todo_list, sentence):
    """Marks the task as completed and saves the changes to the file. Returns True if something has changed."""
    sentence_norm = sentence.strip().lower()
    changed = False
    for item in todo_list:
        if item.sentence.strip().lower() == sentence_norm:
            item.flag = True
            changed = True
    if changed:
        save_all_tasks()
    return changed


def showList(todo_list):
    if not todo_list:
        return "The list is empty"
    message = ""
    for i, item in enumerate(todo_list, 1):
        message += f"{i}. {item.sentence} | Done: {item.flag} | Time: {item.time.strftime('%H:%M')}\n"
    return message


# ---------- Reminders ----------
def reminder_loop():
    while True:
        now = datetime.now().time().replace(second=0, microsecond=0)
        for task in listTODO[:]:
            if task.time.hour == now.hour and task.time.minute == now.minute and not task.flag:
                for user_id in ALLOWED_USERS:
                    bot.send_message(user_id, f"Напоминание: {task.sentence} | Время: {task.time.strftime('%H:%M')}")
                task.flag = True
                save_all_tasks()  # We confirm that the reminder has been sent.
        t.sleep(60)


# ---------------- MAIN CODE ----------------
load_tasks()
threading.Thread(target=reminder_loop, daemon=True).start()


@bot.message_handler(content_types=['text'])
def get_text_messages(message):
    user_id = message.from_user.id

    if user_id not in ALLOWED_USERS:
        bot.send_message(user_id, "You do not have access.")
        return

    text = message.text.lower()

    # user status
    if user_id in user_state:
        state = user_state[user_id]["state"]

        # Adding a task
        if state == "wait_task":
            user_state[user_id]["sentence"] = message.text.strip()
            bot.send_message(user_id, "Now enter the time in HH:MM format.")
            user_state[user_id]["state"] = "wait_time"
            return

        elif state == "wait_time":
            try:
                hours, minutes = map(int, message.text.split(":"))
                time_obj = dt_time(hours, minutes)
                sen = user_state[user_id]["sentence"]
                added = addList(listTODO, sen, time_obj)
                if added:
                    bot.send_message(user_id, f"Task '{sen}' added on {time_obj.strftime('%H:%M')}")
                else:
                    bot.send_message(user_id, f"A task with this text already exists: '{sen}'")
            except Exception:
                bot.send_message(user_id, "Error! Enter the time in HH:MM format.")
            del user_state[user_id]
            return

        # Deleting a task
        elif state == "wait_delete":
            try:
                if message.text.isdigit():
                    idx = int(message.text) - 1
                    if 0 <= idx < len(listTODO):
                        removed = listTODO.pop(idx)
                        save_all_tasks()
                        bot.send_message(user_id, f"Task deleted: {removed.sentence}")
                    else:
                        bot.send_message(user_id, "No such number.")
                else:
                    before = len(listTODO)
                    removed_count = delList(listTODO, message.text)
                    after = len(listTODO)
                    if removed_count > 0 or before != after:
                        bot.send_message(user_id, f"Task deleted: {message.text}")
                    else:
                        bot.send_message(user_id, "Task not found.")
            except Exception as e:
                bot.send_message(user_id, f"Error during deletion: {e}")
            del user_state[user_id]
            return

        # Task completed (check mark)
        elif state == "wait_done":
            try:
                if message.text.isdigit():
                    idx = int(message.text) - 1
                    if 0 <= idx < len(listTODO):
                        listTODO[idx].flag = True
                        save_all_tasks()
                        bot.send_message(user_id, f"Task completed: {listTODO[idx].sentence}")
                    else:
                        bot.send_message(user_id, "No such number.")
                else:
                    changed = doneList(listTODO, message.text)
                    if changed:
                        bot.send_message(user_id, f"Task completed: {message.text}")
                    else:
                        bot.send_message(user_id, "Task not found.")
            except Exception as e:
                bot.send_message(user_id, f"Ошибка: {e}")
            del user_state[user_id]
            return

    # common commands
    if text == "hello":
        bot.send_message(user_id, "Hello! Here are your tasks:")
        bot.send_message(user_id, showList(listTODO))
    elif text == "/help":
        bot.send_message(user_id, "Команды:Commands:\nHello\nAdd\nDelete\nCancel\nShow")
    elif text == "add":
        bot.send_message(user_id, "Enter the text of the task")
        user_state[user_id] = {"state": "wait_task"}
    elif text == "cancel":
        if not listTODO:
            bot.send_message(user_id, "The list is empty, everything is done.")
        else:
            bot.send_message(user_id, "Here is a list of tasks:")
            bot.send_message(user_id, showList(listTODO))
            bot.send_message(user_id, "Write the number or text of the task that has already been completed")
            user_state[user_id] = {"state": "wait_done"}
    elif text == "delete":
        if not listTODO:
            bot.send_message(user_id, "The list is empty, there is nothing to delete.")
        else:
            bot.send_message(user_id, "Here is a list of tasks:")
            bot.send_message(user_id, showList(listTODO))
            bot.send_message(user_id, "Enter the number or text of the task to be deleted")
            user_state[user_id] = {"state": "wait_delete"}
    elif text == "show":
        bot.send_message(user_id, "Here is a list of tasks:")
        bot.send_message(user_id, showList(listTODO))
    else:
        bot.send_message(user_id, "I don't understand you. Write to me /help")


bot.polling(none_stop=True)
