#!/usr/bin/env -P /usr/bin:/usr/local/bin python3 -B
# coding: utf-8

#
#  task_agent
#
#  Created by Ingenuity i/o on 2025/12/11
#
#  Copyright © 2025 Ingenuity i/o. All rights reserved.
#
import ingescape as igs
import sqlite3
import json
import os
from datetime import datetime

DB_PATH = "tasks.db"


class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class task_agent(metaclass=Singleton):

    STATUS_MAPPING = {
        "todo": "à faire",
        "in_progress": "en cours",
        "done": "terminé"
    }

    def __init__(self):
        self.setup_database()

    def setup_database(self):
        """Crée la table si elle n'existe pas."""
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            c.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    summary TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'à faire',
                    priority INTEGER DEFAULT 3,
                    date TEXT
                )
            ''')
            conn.commit()
            print("[TaskAgent] Base de données prête.")

    def add_task(self, summary, priority, date):
        """Ajoute une tâche"""
        print(f"[RECU] Add_Task: {summary} (Priorité: {priority})")
        try:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute(
                    "INSERT INTO tasks (summary, priority, date) VALUES (?, ?, ?)",
                    (summary, priority, date)
                )
                conn.commit()
            
            response_payload = {
                "status": "success",
                "message": f"Tâche '{summary}' ajoutée avec priorité {priority}."
            }
            
        except Exception as e:
            print(f"Erreur ajout: {e}")
            response_payload = {
                "status": "error",
                "message": f"Erreur lors de l'ajout : {str(e)}"
            }
        print(f"[ENVOYÉ] Réponse Add_Task pour '{summary}'")
        igs.output_set_string("task_response", json.dumps(response_payload))

    def get_tasks(self, status):
        """Renvoie la liste des tâches en JSON"""

        db_status = self.STATUS_MAPPING.get(status, status)

        print(f"[RECU] Get_Tasks (Filtre reçu: '{status}' -> Cherché en BDD: '{db_status}')")
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            
            query = "SELECT * FROM tasks"
            params = []
            
            if status and db_status.strip() != "":
                query += " WHERE status = ?"
                params.append(db_status)
            
            query += " ORDER BY priority ASC"
            
            c.execute(query, params)
            rows = c.fetchall()
            conn.close()
            
            tasks_list = [dict(row) for row in rows]
            igs.output_set_string("task_response", json.dumps(tasks_list))
            print(f"[ENVOYÉ] Liste des tâches ({len(tasks_list)} trouvées)")
            
        except Exception as e:
            print(f"Erreur lecture: {e}")
            igs.output_set_string("task_response", "[]")


    def update_task_status(self,summary, new_status):
        """Met à jour le statut d'une tâche"""

        db_status = self.STATUS_MAPPING.get(new_status, new_status)

        print(f"[RECU] Update_Task_Status: {summary} -> {new_status}")
        try:
            with sqlite3.connect(DB_PATH) as conn:
                c = conn.cursor()
                c.execute(
                    "UPDATE tasks SET status = ? WHERE LOWER(summary) = LOWER(?)",
                    (new_status, summary)
                )
                rows_affected = c.rowcount
                conn.commit()
            
            if rows_affected > 0:
                response_payload = {
                    "status": "success",
                    "message": f"Tâche '{summary}' passée en '{new_status}'."
                }
            else:
                 response_payload = {
                    "status": "error",
                    "message": f"Tâche '{summary}' introuvable."
                }
            
        except Exception as e:
            print(f"Erreur mise à jour: {e}")
            response_payload = {
                "status": "error",
                "message": f"Erreur technique : {str(e)}"
            }
        print(f"[ENVOYÉ] Réponse Update_Task_Status pour '{summary}'")
        igs.output_set_string("task_response", json.dumps(response_payload))