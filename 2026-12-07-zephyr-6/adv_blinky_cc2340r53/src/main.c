/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * Non-connectable BLE advertising while LED0 blinks.
 *
 * The LED is toggled from the expiry function of a periodic Zephyr kernel
 * timer (k_timer) using the Zephyr GPIO API.
 * Target board: lp_em_cc2340r53/cc2340r53.
 */

#include <zephyr/kernel.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/printk.h>
#include <zephyr/bluetooth/bluetooth.h>

#define LED_PIN           GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios)
#define LED_TOGGLE_MS     500
#define STATUS_PERIOD_MS  5000

static const struct gpio_dt_spec led = LED_PIN;
static atomic_t toggle_count;

static const struct bt_data ad[] = {
	BT_DATA_BYTES(BT_DATA_FLAGS, BT_LE_AD_NO_BREDR),
	BT_DATA(BT_DATA_NAME_COMPLETE, CONFIG_BT_DEVICE_NAME,
		sizeof(CONFIG_BT_DEVICE_NAME) - 1),
};

static void led_timer_handler(struct k_timer *timer)
{
	ARG_UNUSED(timer);

	gpio_pin_toggle_dt(&led);
	atomic_inc(&toggle_count);
}

static K_TIMER_DEFINE(led_timer, led_timer_handler, NULL);

static int led_blink_start(void)
{
	int err;

	if (!gpio_is_ready_dt(&led)) {
		return -ENODEV;
	}

	err = gpio_pin_configure_dt(&led, GPIO_OUTPUT_INACTIVE);
	if (err != 0) {
		return err;
	}

	k_timer_start(&led_timer, K_MSEC(LED_TOGGLE_MS), K_MSEC(LED_TOGGLE_MS));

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
