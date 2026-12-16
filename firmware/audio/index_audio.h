#pragma once
// INDEX right board. Generic reads leave the PUYA flash QE bit untouched.
pico_board_cmake_set(PICO_PLATFORM, rp2350)
#define PICO_RP2350A 0
#define PICO_BOOT_STAGE2_CHOOSE_GENERIC_03H 1
#define PICO_FLASH_SPI_CLKDIV 4
pico_board_cmake_set_default(PICO_FLASH_SIZE_BYTES, (4 * 1024 * 1024))
#define PICO_FLASH_SIZE_BYTES (4 * 1024 * 1024)
