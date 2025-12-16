#!/usr/bin/env -P /usr/bin:/usr/local/bin python3 -B
# coding: utf-8

#
#  input_keyboard_agent.py
#  input_keyboard_agent
#  Created by Ingenuity i/o on 2025/12/14
#
# "no description"
#
import ingescape as igs
import string

class Singleton(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super(Singleton, cls).__call__(*args, **kwargs)
        return cls._instances[cls]


class input_keyboard_agent(metaclass=Singleton):
    def __init__(self):
        pass
        self.buffer_string = []

    def get_keyboard_data(self):
        while (self.buffer_string != "/quit"): 
            self.buffer_string = input("Commande à envoyer : ")
            igs.output_set_string("keyboard_return", self.buffer_string)


