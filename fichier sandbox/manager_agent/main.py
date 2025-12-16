#!/usr/bin/env -P /usr/bin:/usr/local/bin python3 -B
# coding: utf-8

#
#  manager_agent_1
#
#  Created by Ingenuity i/o on 2025/12/13
#
#  Copyright © 2025 Ingenuity i/o. All rights reserved.
#

import sys
import ingescape as igs

#inputs
def input_callback(io_type, name, value_type, value, my_data):
    # add code here if needed
    pass

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("usage: python3 main.py agent_name network_device port")
        devices = igs.net_devices_list()
        print("Please restart with one of these devices as network_device argument:")
        for device in devices:
            print(f" {device}")
        exit(0)

    igs.agent_set_name(sys.argv[1])
    igs.definition_set_class("manager_agent_1")
    igs.log_set_console(True)
    igs.log_set_file(True, None)
    igs.set_command_line(sys.executable + " " + " ".join(sys.argv))

    igs.debug(f"Ingescape version: {igs.version()} (protocol v{igs.protocol()})")

    igs.input_create("task_response", igs.STRING_T, None)
    igs.observe_input("task_response", input_callback, None)
    igs.input_create("llm_response", igs.STRING_T, None)
    igs.observe_input("llm_response", input_callback, None)
    igs.input_create("user_input", igs.STRING_T, None)
    igs.observe_input("user_input", input_callback, None)

    igs.output_create("request_to_task_agent", igs.STRING_T, None)
    igs.output_create("request_to_llm", igs.STRING_T, None)
    igs.output_create("display_text", igs.STRING_T, None)

    igs.start_with_device(sys.argv[2], int(sys.argv[3]))

    input()

    igs.stop()

