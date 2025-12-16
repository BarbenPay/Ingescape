#!/usr/bin/env -P /usr/bin:/usr/local/bin python3 -B
# coding: utf-8

#
#  email_agent
#
#  Created by Ingenuity i/o on 2025/12/14
#
#  Copyright © 2025 Ingenuity i/o. All rights reserved.
#
import datetime
import imaplib
import json
import ingescape as igs
from email.header import decode_header
import email


class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class email_agent(metaclass=Singleton):
    def __init__(self):
        self.email_address = None
        self.email_token_access = None
        self.imap_server = None

    def set_email_address(self, email_address):
        self.email_address = email_address

    def set_email_token_access(self, email_token_access):
        self.email_token_access = email_token_access

    def set_imap_server(self, imap_server):
        self.imap_server = imap_server

    def get_emails(self):
        if self.email_address and self.email_token_access and self.imap_server:
            print(f"[EMAIL AGENT] Retrieving emails for {self.email_address} from {self.imap_server}")

            try:
                mail = imaplib.IMAP4_SSL(self.imap_server)
                mail.login(self.email_address, self.email_token_access)
                mail.select('inbox')
                status, data = mail.search(None, 'ALL')
                
                if status != 'OK':
                    return []

                mail_ids = data[0].split()
                nb_emails = len(mail_ids)
                nb_to_fetch = min(3, nb_emails)

                if nb_to_fetch == 0:
                    print("[EMAIL AGENT] Boîte vide.")
                    return []

                latest_mail_ids = mail_ids[-nb_to_fetch:]

                emails = []

                for mail_id in reversed(latest_mail_ids):
                    status, data = mail.fetch(mail_id, '(RFC822)')
                    if status == 'OK':
                        emails.append(data[0][1])
                
                mail.logout()
                print(f"[EMAIL AGENT] {len(emails)} emails récupérés. Analyse...")
                self.parse_emails(emails)
                
            except Exception as e:
                print(f"Erreur lors de la récupération des e-mails: {e}")
                return []
        else:
            print("Email address, token access, or IMAP server not set.")

    def parse_emails(self, raw_emails_list):
        
        payloads = []

        for raw_bytes in raw_emails_list:
            print(f"[EMAIL AGENT] Parsing email.")
            msg = email.message_from_bytes(raw_bytes)
    
            sender, encoding = decode_header(msg.get('From'))[0]
            if isinstance(sender, bytes):
                sender = sender.decode(encoding if encoding else 'utf-8')
            sender_email = email.utils.parseaddr(sender)[1]

            subject, encoding = decode_header(msg['Subject'])[0]
            if isinstance(subject, bytes):
                subject = subject.decode(encoding if encoding else 'utf-8')
    
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get('Content-Disposition'))
                    if content_type == 'text/plain' and 'attachment' not in content_disposition:
                        body = part.get_payload(decode=True).decode()
                        break
            else:
                try:
                    body = msg.get_payload(decode=True).decode()
                except: pass

            if not body: body = "(Corps vide ou illisible)"


            payload = {
                "sender_email": sender_email,
                "subject": subject,
                "body": body[:1000]
            }

            payloads.append(payload)
        
        self.send_analysis_request(payloads)

    def send_analysis_request(self, payloads):
        print("[EMAIL AGENT] Parsed emails received, beginning analysis request.")

        emails_text_block = ""
        for i, p in enumerate(payloads):
            emails_text_block += f"""
            ### EMAIL {i} ###
            Expéditeur: {p['sender_email']}
            Sujet: {p['subject']}
            Corps: {p['body']}
            """

        analysis_prompt = f"""
            [INST]
            Tu es un assistant IA expert qui analyse des e-mails. Ta tâche est de lire un e-mail (expéditeur, sujet et corps) et de renvoyer une analyse au format JSON. L'expéditeur est un indice crucial pour déterminer l'importance.

            ### EXEMPLE PARFAIT ###
                ### EMAIL 1 ###
                Expéditeur: notifications@github.com
                Sujet: [CodeReader] New issue: "Bug in UI"
                Corps: A new issue has been created in your repository...
                ### EMAIL 2 ###
                Expéditeur: carrieres@airbus.com
                Sujet: Retour sur la demande de stage
                Corps: Bonjour, Nous avons bien réceptionné votre candidature et nous vous en remercions. Nous n’avons pas d'opportunité correspondant à votre projet professionnel, nous ne sommes donc pas en mesure de vous accueillir au sein de la communauté AIRBUS. Nous vous souhaitons pleine réussite dans vos recherches et vous invitons à consulter régulièrement nos offres d'emploi.
                        Pour en savoir plus sur les traitements de vos données personnelles réalisés par AIRBUS ou consulter les modalités d'exercice de vos droits, vous pouvez consulter la politique de confidentialité de AIRBUS ou contacter le Délégué à la Protection des Données (DPO) en adressant un e-mail à l’adresse électronique suivante : dpd@AIRBUS.fr

            Réponse attendue:
            ```json
            {{
            "EMAIL_1": {{
            "resume": "Un nouveau ticket (bug UI) a été ouvert sur le dépôt CodeReader de GitHub.",
            "importance": 4,
            "action_requise": "Consulter"
            }}
            "EMAIL_2": {{
            "resume": "Après examen, Airbus n'a pas d'opportunité de stage correspondant votre projet professionnel et ne peut pas donner suite à votre candidature.",
            "importance": 3,
            "action_requise": "Aucune"
            }}
            }}
            ```
            
            Attention les emails dans l'exemple sont fictifs et servent uniquement à illustrer le format de la réponse attendue. Ils ne doivent pas être pris en compte dans l'analyse.
            Attention, l'importance est sur une échelle de 1 à 5 (1 = faible, 5 = très élevée). Les messages publicitaires(ubereat, dominos) ou sans intérêt doivent être notés 1 ou 2. Les messages de contacts importants (employeur, famille, amis proches) doivent être notés 4 ou 5.
            

            ### E-MAIL À ANALYSER ###

            {emails_text_block}

            Réponse attendue (JSON uniquement):
            [/INST]
            """
        
        payload_to_llm = json.dumps({
            "topic" : "email_analysis",
            "sender_agent_name": "email_agent",
            "sender_agent_uuid": igs.agent_uuid(),
            "prompt" : analysis_prompt,
            "max_tokens" : 2000
        })

        igs.output_set_string("emails_json", payload_to_llm)
        print("[EMAIL AGENT] Demande d'analyse envoyée.")