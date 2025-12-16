#!/usr/bin/env -P /usr/bin:/usr/local/bin python3 -B
# coding: utf-8

#
#  llm_agent
#
#  Created by Ingenuity i/o on 2025/12/11
#
#  Copyright © 2025 Ingenuity i/o. All rights reserved.
#
import ingescape as igs
import json
from llama_cpp import Llama
import os


MODEL_PATH = "C:\\Users\\jeanb\\Documents\\Ingescape\\sandbox\\llm_agent\\src\\mistral-7b-instruct-v0.2.Q4_K_M.gguf" # ADAPTER LE CHEMIN


class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class llm_agent(metaclass=Singleton):
    def __init__(self):
        print("[LLM AGENT] Chargement du modèle Mistral en cours...")
        try:
            self.llm = Llama(
                model_path=MODEL_PATH,
                n_gpu_layers=-1,
                n_ctx=4096,
                n_batch=124,
                flash_attn=False,
                verbose=True
            )
            print("[LLM AGENT] Modèle chargé avec succès.")
        except Exception as e:
            print(f"[LLM AGENT] ERREUR CRITIQUE au chargement du modèle : {e}")
            self.llm = None


    # services
    def generate_text(self, sender_agent_name, sender_agent_uuid, topic, Prompt, Max_Tokens):
        """
        Service appelé par le Manager. 
        Reçoit un prompt, fait tourner le LLM, et renvoie la réponse.
        """
        print(f"[LLM AGENT] Reçu prompt de {sender_agent_name}...")
        print(f"[LLM AGENT] Prompt: {Prompt}")
        
        if self.llm is None:
            return False, "Erreur: Modèle non chargé."

        try:
            output = self.llm(
                Prompt,
                max_tokens=Max_Tokens if Max_Tokens > 0 else 500,
                stop=["[INST]", "USER:"],
                echo=False
            )
            response_text = output["choices"][0]["text"].strip()
            print("[LLM AGENT] Génération terminée.")
            
            igs.output_set_string(
                "response_output",
                json.dumps({
                    "token": topic,
                    "result": response_text
                })
            )
            
        except Exception as e:
            print(f"Erreur inférence : {e}")
            return ("Erreur lors de la génération",)


