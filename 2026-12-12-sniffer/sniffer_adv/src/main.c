/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * BLE advertiser to be observed with a sniffer.
 *
 * - Legacy connectable and scannable advertising (ADV_IND) every 100 ms
 * - A counter and the uptime in Manufacturer Specific Data, updated every second
 * - Scan response: Appearance, Tx Power Level and URI
 * - Battery Service, notified every second while a central is subscribed
 * Target board: nrf54l15dk/nrf54l15/cpuapp.
 */

#include <zephyr/kernel.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/printk.h>
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/conn.h>
#include <zephyr/bluetooth/uuid.h>
#include <zephyr/bluetooth/services/bas.h>

#define ADV_INTERVAL_UNITS 160 /* 160 * 0.625 ms = 100 ms */

/* Manufacturer Specific Data (all fields little endian)
 * [0..1] Company ID 0xFFFF (reserved for tests)
 * [2..3] sequence number
 * [4..7] uptime in seconds
 */
static uint8_t mfg_data[8] = {0xff, 0xff};

/* Advertising data: 29 of 31 bytes */
static const struct bt_data ad[] = {
	BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)),
	BT_DATA(BT_DATA_NAME_COMPLETE, CONFIG_BT_DEVICE_NAME,
		sizeof(CONFIG_BT_DEVICE_NAME) - 1),
	BT_DATA_BYTES(BT_DATA_UUID16_ALL, BT_UUID_16_ENCODE(BT_UUID_BAS_VAL)),
	BT_DATA(BT_DATA_MANUFACTURER_DATA, mfg_data, sizeof(mfg_data)),
};

/* Scan response data: 29 of 31 bytes */
static const struct bt_data sd[] = {
	BT_DATA_BYTES(BT_DATA_GAP_APPEARANCE,
		      BT_BYTES_LIST_LE16(CONFIG_BT_DEVICE_APPEARANCE)),
	BT_DATA_BYTES(BT_DATA_TX_POWER, (uint8_t)CONFIG_BT_CTLR_TX_PWR_DBM),
	/* 0x17 is the URI scheme code for "https:" */
	BT_DATA_BYTES(BT_DATA_URI, 0x17, '/', '/', 'z', 'e', 'p', 'h', 'y', 'r',
		      'p', 'r', 'o', 'j', 'e', 'c', 't', '.', 'o', 'r', 'g'),
};

static void adv_start(struct k_work *work)
{
	int err;

	ARG_UNUSED(work);

	/* USE_IDENTITY keeps the address fixed, which makes sniffer filters easy */
	err = bt_le_adv_start(BT_LE_ADV_PARAM(BT_LE_ADV_OPT_CONN | BT_LE_ADV_OPT_USE_IDENTITY,
					      ADV_INTERVAL_UNITS, ADV_INTERVAL_UNITS, NULL),
			      ad, ARRAY_SIZE(ad), sd, ARRAY_SIZE(sd));
	if (err) {
		printk("Advertising failed to start (err %d)\n", err);
		return;
	}

	printk("Advertising started\n");
}

static K_WORK_DEFINE(adv_work, adv_start);

static void connected(struct bt_conn *conn, uint8_t err)
{
	ARG_UNUSED(conn);

	printk("Connected (err 0x%02x)\n", err);
}

static void disconnected(struct bt_conn *conn, uint8_t reason)
{
	ARG_UNUSED(conn);

	printk("Disconnected (reason 0x%02x)\n", reason);
}

/* The connection object is free again, so advertising can be restarted */
static void recycled(void)
{
	k_work_submit(&adv_work);
}

BT_CONN_CB_DEFINE(conn_callbacks) = {
	.connected = connected,
	.disconnected = disconnected,
	.recycled = recycled,
};

int main(void)
{
	bt_addr_le_t addr;
	size_t count = 1;
	char addr_str[BT_ADDR_LE_STR_LEN];
	uint16_t seq = 0;
	uint8_t battery = 100;
	int err;

	printk("Starting Sniffer Adv\n");

	err = bt_enable(NULL);
	if (err) {
		printk("Bluetooth init failed (err %d)\n", err);
		return 0;
	}

	bt_id_get(&addr, &count);
	bt_addr_le_to_str(&addr, addr_str, sizeof(addr_str));
	printk("Identity: %s\n", addr_str);

	k_work_submit(&adv_work);

	while (1) {
		k_sleep(K_SECONDS(1));

		seq++;
		sys_put_le16(seq, &mfg_data[2]);
		sys_put_le32((uint32_t)(k_uptime_get() / MSEC_PER_SEC), &mfg_data[4]);

		/* -EAGAIN: not advertising because a central is connected */
		err = bt_le_adv_update_data(ad, ARRAY_SIZE(ad), sd, ARRAY_SIZE(sd));
		if (err && err != -EAGAIN) {
			printk("Advertising update failed (err %d)\n", err);
		}

		battery = (battery > 1) ? battery - 1 : 100;
		(void)bt_bas_set_battery_level(battery);
	}

	return 0;
}
