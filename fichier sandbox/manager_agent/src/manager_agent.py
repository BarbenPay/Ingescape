#!/usr/bin/env -P /usr/bin:/usr/local/bin python3 -B
# coding: utf-8

#
#  manager_agent
#
#  Created by Ingenuity i/o on 2025/12/13
#
#  Copyright © 2025 Ingenuity i/o. All rights reserved.
#
import ingescape as igs
import json
import re
from datetime import datetime, timedelta


class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class manager_agent(metaclass=Singleton):
    def __init__(self):
        pass


    def on_start(self):
        """Démarrage : Message de bienvenue"""
        print("[MANAGER] Démarrage...")
        msg = "👋 Bonjour ! Je suis prêt.\n " \
        "Je peux ajouter une tache si vous me dites 'Ajoute la tâche urgente 'Finir le projet Ingescape' pour demain'\n " \
        "Je peux aussi vous afficher les taches que vous devez réalisé en ecrivant 'Montre moi mes taches'\n." \
        "Je peux aussi modifier le status d'une tache si vous l'avez terminé. 'J'ai finis le projet Ingescape, supprime le de mes taches'"\
        "Je peux aussi vous analyser vos emails en ecrivant 'Analyse mes derniers emails'\n."
        self._send_to_whiteboard(msg)
    
    def process_user_input(self, user_text):
        if not user_text:
            return
            
        print(f"[MANAGER] Input Reçu : {user_text}")
        self._send_to_whiteboard("⏳ Analyse en cours...")

        today = datetime.now().strftime("%Y-%m-%d")
        prompt = f"""
        [INST] 
        Tu es un expert en traitement du langage. Ta mission est de décomposer la demande de l'utilisateur en une intention et des entités précises.
        Réponds UNIQUEMENT avec un objet JSON.

        ### Intentions possibles
        1. "add_task" (args: summary, priority (int), date (YYYY-MM-DD)).
        2. "get_tasks" (args: status ('todo'/'done'/'')).
        3. "update_task_status" (args: task_id (int), new_status ('todo'/'in_progress'/'done')).
        4. "request_email_analysis".

        ### Entités à extraire
        - "summary": Le titre ou la description.
        - "date": La date d'un événement ou l'échéance d'une tâche (format AAAA-MM-DD).
        - "priority": La priorité d'une tâche (1 pour 'urgent', 2 pour 'moyen', 3 pour 'normal'). Par défaut 3.
        - "status": Le statut d'une tâche ('à faire', 'en cours', 'terminé').

        Exemple : "ajoute la tâche urgente 'Finir le rapport' pour demain" -> {{"intent": "add_task", "summary": "Finir le rapport", "priority": 1, "date": "{(datetime.now() + timedelta(days=1)).strftime('%Y-%m-%d')}"}}
        Exemple : "montre-moi mes tâches à faire" -> {{"intent": "get_tasks", "status": "todo"}}
        Exemple : "J'ai finis le rapport. Tu peux modifier son status" -> {{"intent": "update_task_status", "summary": "Finir le rapport", "new_status": "done"}}
        Exemple : "analyse mes derniers emails" -> {{"intent": "request_email_analysis"}}

        ### DEMANDE À ANALYSER ###
        Date actuelle: {today}
        Demande: "{user_text}"
        
        [/INST]
        """

        payload = {
            "topic": "intent_analysis",
            "sender_agent_name": "manager_agent",
            "sender_agent_uuid": igs.agent_uuid(),
            "prompt": prompt,
            "max_tokens": 200
        }
        igs.output_set_string("request_to_llm", json.dumps(payload))

    def process_llm_response(self, json_string):
        """Appelé quand le LLM renvoie sa réponse sur l'entrée 'llm_response'"""
        try:
            data = json.loads(json_string)
            token = data.get("token")
            llm_text = data.get("result", "")

            print(f"[MANAGER] Retour LLM (Token: {token})")

            if token == "intent_analysis":
                self._analyze_intent_and_act(llm_text)
            elif token == "email_analysis":
                self._display_email_analysis(llm_text)
            else:
                print(f"[MANAGER] Token inconnu du LLM : {token}")

        except Exception as e:
            print(f"[MANAGER] Erreur parsing LLM response: {e}")
            self._send_to_whiteboard("❌ Erreur technique (LLM JSON).")

    def _analyze_intent_and_act(self, llm_text):
        """Extrait l'intention du texte brut du LLM et appelle Task Agent"""
        intent_data = {}
        
        """On fait pareil que dans la fonction _display_email_analysis en supprimant toutes les erreurs provenent du llm"""

        try:
            json_str = llm_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
            
            start_idx = json_str.find("{")
            end_idx = json_str.rfind("}")
            if start_idx != -1 and end_idx != -1:
                json_str = json_str[start_idx : end_idx + 1]

            intent_data = json.loads(json_str)
        
        except json.JSONDecodeError as e:
            print(f"[MANAGER] ⚠️ Erreur de parsing JSON : {e}")
            print(f"[MANAGER] Tentative de correction automatique des antislashs...")
            try:
                corrected_str = json_str.replace("\\", "\\\\")
                intent_data = json.loads(corrected_str)
            except:
                self._send_to_whiteboard("❌ Erreur technique : Le LLM a renvoyé un format invalide.")
                return

        print (f"[MANAGER] Données d'intention extraites : {intent_data}")
        
        print (f"[MANAGER] Données d'intention extraites : {intent_data}")

        if not intent_data:
            self._send_to_whiteboard("🤔 Je n'ai pas compris.")
            return

        intent = intent_data.get("intent") or intent_data.get("intention")
        print(f"[MANAGER] Intention identifiée : {intent}")

        if intent == "add_task":
            task_payload = {
                "action": "add_task",
                "summary": intent_data.get("summary", "Tâche sans nom"),
                "priority": int(intent_data.get("priority", 1)),
                "date": intent_data.get("date", datetime.now().strftime("%Y-%m-%d"))
            }
            igs.output_set_string("request_to_task", json.dumps(task_payload))

        elif intent == "get_tasks":
            task_payload = {
                "action": "get_tasks",
                "status": intent_data.get("status", "")
            }
            igs.output_set_string("request_to_task", json.dumps(task_payload))

        elif intent == "update_task_status":
            task_payload = {
                "action": "update_task_status",
                "summary": intent_data.get("summary", ""),
                "new_status": intent_data.get("new_status", "")
            }
            igs.output_set_string("request_to_task", json.dumps(task_payload))

        elif intent == "request_email_analysis":
            igs.output_set_impulsion("request_email_analysis")
        else:
            self._send_to_whiteboard("Je ne sais pas faire ça.")

    def handle_task_response(self, json_string):
        """Appelé quand le Task Agent répond sur l'entrée 'task_response'"""
        try:
            print(f"[MANAGER] Réponse Task Agent reçue.")
            data = json.loads(json_string)
            if "status" in data and "message" in data:
                if data["status"] == "success":
                    self._send_to_whiteboard(f"✅ {data['message']}")
                else:
                    self._send_to_whiteboard(f"⚠️ Problème : {data['message']}")

            elif isinstance(data, list):
                self._format_and_display_list(data)
            
            elif "tasks" in data:
                self._format_and_display_list(data["tasks"])
                
            else:
                print(f"[MANAGER] Format réponse Task inconnu : {data}")

        except Exception as e:
            print(f"[MANAGER] Erreur parsing Task response: {e}")

    def _format_and_display_list(self, tasks_list):
        """Formate la liste des tâches pour l'affichage sur le Whiteboard."""
        if not tasks_list:
            self._send_to_whiteboard("📭 Aucune tâche trouvée.")
            return

        msg = "📋 <b>Vos Tâches :</b>\n\n"
        
        for task in tasks_list:
            summary = task.get("summary", "Sans titre")
            status = task.get("status", "inconnu")
            priority = task.get("priority", 3)
            date = task.get("date", "Pas de date")

            icon = "🟢"
            if priority == 1: 
                icon = "🔴 <b>URGENT</b>"
            elif priority == 2: 
                icon = "🟠"

            msg += f"{icon} {summary}\n"
            msg += f"   <i>Statut : {status} | Échéance : {date}</i>\n"
            msg += "----------------\n"

        self._send_to_whiteboard(msg)

    def _display_email_analysis(self, llm_text):
        """Affiche l'analyse d'un email reçue du LLM"""
        print(llm_text)
        try:


            """Il faut faire ça parce que des fois le llm renvoie du texte avant et après le json"""
            json_str = llm_text
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "{" in json_str:
                start = json_str.find("{")
                end = json_str.rfind("}") + 1
                json_str = json_str[start:end]

            analysis_data = json.loads(json_str)

            msg = "📧 <b>Analyse des Emails :</b><br><br>"
            count = 0
            for key, email_info in analysis_data.items():
                if key.startswith("EMAIL_"):
                    resume = email_info.get("resume", "Pas de résumé.")
                    importance = email_info.get("importance", "?")
                    action = email_info.get("action_requise", "Aucune")
                    
                    icon = "🟢"
                    if isinstance(importance, int) and importance >= 4:
                        icon = "🔴"
                    elif isinstance(importance, int) and importance == 3:
                        icon = "🟠"

                    msg += f"{icon} <b>Email {count+1}</b> (Imp: {importance})<br>"
                    msg += f"&nbsp;&nbsp;&nbsp;<i>Action : {action}</i><br>"
                    msg += f"&nbsp;&nbsp;&nbsp;Résumé : {resume}<br>"
                    msg += "--------------------------------<br>"
                    count += 1

            if count == 0:
                msg += "Aucune analyse valide trouvée dans la réponse."

            self._send_to_whiteboard(msg)

        except json.JSONDecodeError:
            print(f"[MANAGER] Erreur : Le LLM n'a pas renvoyé un JSON valide.\nReçu: {llm_text}")
            self._send_to_whiteboard("❌ Erreur : Le LLM a mal formaté sa réponse (pas de JSON).")
        except Exception as e:
            print(f"[MANAGER] Erreur parsing Email analysis: {e}")
            self._send_to_whiteboard(f"❌ Erreur technique : {e}")
    
    def _send_to_whiteboard(self, text):
        igs.service_call("Whiteboard", "chatAs", ("Assistant",text,),"display_text")
    


