#pragma once
namespace frikkbot_theta {
bool active();
void init();
void tick();
void stop_now();
void command(bool anticlockwise);
void stop_command();
void report();
}
