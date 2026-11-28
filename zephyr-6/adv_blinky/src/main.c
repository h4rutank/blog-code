/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * Non-connectable BLE advertising while LED0 blinks.
 *
 * The LED is driven from a hardware timer interrupt using the Nordic HAL
 * (nrfx TIMER driver and nrf_gpio) instead of the Zephyr GPIO/timer APIs.
 * Target board: nrf54l15dk/nrf54l15/cpuapp.
 */

#include <zephyr/kernel.h>
#include <zephyr/irq.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/printk.h>
#include <zephyr/bluetooth/bluetooth.h>

#include <soc_nrf_common.h>
#include <hal/nrf_gpio.h>
#include <nrfx_timer.h>

#define LED_PIN           NRF_DT_GPIOS_TO_PSEL(DT_ALIAS(led0), gpios)
#define LED_TOGGLE_MS     500
#define STATUS_PERIOD_MS  5000

#define TIMER_NODE        DT_NODELABEL(timer20)
#define TIMER_FREQ_HZ     1000000

static nrfx_timer_t led_timer = NRFX_TIMER_INSTANCE(NRF_TIMER20);
static atomic_t toggle_count;

static const struct bt_data ad[] = {
	BT_DATA_BYTES(BT_DATA_FLAGS, BT_LE_AD_NO_BREDR),
	BT_DATA(BT_DATA_NAME_COMPLETE, CONFIG_BT_DEVICE_NAME,
		sizeof(CONFIG_BT_DEVICE_NAME) - 1),
};

static void led_timer_handler(nrf_timer_event_t event_type, void *context)
{
	ARG_UNUSED(context);

	if (event_type == NRF_TIMER_EVENT_COMPARE0) {
		nrf_gpio_pin_toggle(LED_PIN);
		atomic_inc(&toggle_count);
	}
}

static int led_blink_start(void)
{
	nrfx_timer_config_t config = NRFX_TIMER_DEFAULT_CONFIG(TIMER_FREQ_HZ);
	int err;

	config.bit_width = NRF_TIMER_BIT_WIDTH_32;

	nrf_gpio_cfg_output(LED_PIN);
	nrf_gpio_pin_clear(LED_PIN);

	IRQ_CONNECT(DT_IRQN(TIMER_NODE), DT_IRQ(TIMER_NODE, priority),
		    nrfx_timer_irq_handler, &led_timer, 0);

	err = nrfx_timer_init(&led_timer, &config, led_timer_handler);
	if (err != 0) {
		return err;
	}

	nrfx_timer_extended_compare(&led_timer, NRF_TIMER_CC_CHANNEL0,
				    nrfx_timer_ms_to_ticks(&led_timer, LED_TOGGLE_MS),
				    NRF_TIMER_SHORT_COMPARE0_CLEAR_MASK, true);
	nrfx_timer_enable(&led_timer);

	return 0;
}

int main(void)
{
	int err;

	printk("Starting Adv Blinky\n");

	err = led_blink_start();
	if (err) {
		printk("LED timer init failed (err %d)\n", err);
		return 0;
	}

	err = bt_enable(NULL);
	if (err) {
		printk("Bluetooth init failed (err %d)\n", err);
		return 0;
	}

	printk("Bluetooth initialized\n");

	err = bt_le_adv_start(BT_LE_ADV_NCONN_IDENTITY, ad, ARRAY_SIZE(ad),
			      NULL, 0);
	if (err) {
		printk("Advertising failed to start (err %d)\n", err);
		return 0;
	}

	printk("Advertising started, LED blinking\n");

	while (1) {
		k_msleep(STATUS_PERIOD_MS);
		printk("LED toggles: %ld\n", (long)atomic_get(&toggle_count));
	}

	return 0;
}
