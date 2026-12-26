#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <poll.h>
#include <dirent.h>
#include <errno.h>

static int is_dream_mac_le(const uint8_t le[6]) {
    return (le[5] == 0x00 && le[4] == 0x09 && le[3] == 0x34);
}

static int parse_mac_le(const char *s, uint8_t le[6]) {
    unsigned int m[6];
    if (!s || strlen(s) != 17) return -1;
    if (sscanf(s, "%02x:%02x:%02x:%02x:%02x:%02x",
               &m[0], &m[1], &m[2], &m[3], &m[4], &m[5]) != 6)
        return -1;
    for (int i = 0; i < 6; i++) le[5 - i] = (uint8_t)m[i];
    return is_dream_mac_le(le) ? 0 : -1;
}

static void format_mac_le(const uint8_t le[6], char out[18]) {
    snprintf(out, 18, "%02X:%02X:%02X:%02X:%02X:%02X",
             le[5], le[4], le[3], le[2], le[1], le[0]);
}

static void drain_fd(int fd, int wait_ms) {
    struct pollfd pfd = { .fd = fd, .events = POLLIN };
    uint8_t buf[512];
    int loops = (wait_ms > 0) ? (wait_ms / 250) : 1;
    if (loops < 1) loops = 1;
    for (int i = 0; i < loops; i++) {
        int ret = poll(&pfd, 1, wait_ms > 0 ? 250 : 0);
        if (ret > 0 && (pfd.revents & POLLIN)) {
            while (read(fd, buf, sizeof(buf)) > 0) {}
        }
    }
}

static size_t parse_packet(const uint8_t *buf, ssize_t n, char *out, size_t pos, size_t max_out) {
    if (n >= 8 && buf[0] == 0x62 && is_dream_mac_le(&buf[2]) && pos + 64 < max_out) {
        char mac[18];
        format_mac_le(&buf[2], mac);
        int conn = (n >= 9 && ((buf[8] & 0x01) || buf[8] == 0x6d)) ? 1 : 0;
        pos += snprintf(out + pos, max_out - pos, "DEV|%s|CONN=%d\n", mac, conn);
        return pos;
    }
    if (n >= 13 && is_dream_mac_le(&buf[6]) && pos + 64 < max_out) {
        char mac[18];
        format_mac_le(&buf[6], mac);
        pos += snprintf(out + pos, max_out - pos, "DEV|%s|CONN=%d\n", mac, (buf[12] == 0x6d) ? 1 : 0);
        return pos;
    }
    if (n >= 8 && is_dream_mac_le(&buf[0]) && pos + 128 < max_out) {
        char mac[18];
        format_mac_le(&buf[0], mac);
        if (n >= 10 && buf[7] >= 0x20 && buf[7] < 0x7f) {
            char name[64] = {0};
            size_t nlen = (size_t)(n - 7);
            if (nlen >= sizeof(name)) nlen = sizeof(name) - 1;
            memcpy(name, &buf[7], nlen);
            pos += snprintf(out + pos, max_out - pos, "DEV|%s|CONN=0\n", mac);
            pos += snprintf(out + pos, max_out - pos, "RSSI|%s|%d\n", mac, (int8_t)buf[6]);
            pos += snprintf(out + pos, max_out - pos, "NAME|%s|%s\n", mac, name);
        } else if (n == 8) {
            int conn = (buf[6] == 0x01) ? 1 : 0;
            pos += snprintf(out + pos, max_out - pos, "DEV|%s|CONN=%d\n", mac, conn);
            if (buf[7] > 0 && buf[7] <= 100) {
                pos += snprintf(out + pos, max_out - pos, "BAT|%s|%d\n", mac, buf[7]);
            }
        }
    }
    return pos;
}

int dreamble_query(int do_scan, char *out, size_t max_out) {
    if (!out || max_out == 0) return -1;
    out[0] = '\0';
    int fd = open("/dev/ble", O_RDWR | O_NONBLOCK);
    if (fd < 0) return -1;

    drain_fd(fd, 0);
    uint8_t init_cmd[1] = { 0x62 };
    (void)write(fd, init_cmd, 1);

    size_t pos = 0;
    struct pollfd pfd = { .fd = fd, .events = POLLIN };
    uint8_t buf[512];

    if (do_scan) {
        drain_fd(fd, 250);
        uint8_t scan_on[2]  = { 0x66, 0x01 };
        uint8_t scan_off[1] = { 0x67 };
        (void)write(fd, scan_on, 2);

        for (int i = 0; i < 16; i++) {
            if (poll(&pfd, 1, 250) > 0 && (pfd.revents & POLLIN)) {
                ssize_t n;
                while ((n = read(fd, buf, sizeof(buf))) > 0) {
                    pos = parse_packet(buf, n, out, pos, max_out);
                }
            }
        }
        (void)write(fd, scan_off, 1);
        drain_fd(fd, 250);
    } else {
        for (int i = 0; i < 2; i++) {
            if (poll(&pfd, 1, 250) > 0 && (pfd.revents & POLLIN)) {
                ssize_t n;
                while ((n = read(fd, buf, sizeof(buf))) > 0) {
                    pos = parse_packet(buf, n, out, pos, max_out);
                }
            }
        }
    }
    close(fd);
    return (int)pos;
}

int dreamble_connect(const char *mac_str, int connect) {
    uint8_t le[6];
    if (parse_mac_le(mac_str, le) < 0) return -1;
    int fd = open("/dev/ble", O_RDWR | O_NONBLOCK);
    if (fd < 0) return -1;
    drain_fd(fd, 0);
    uint8_t init_cmd[1] = { 0x62 };
    (void)write(fd, init_cmd, 1);
    drain_fd(fd, 250);

    ssize_t w1, w2;
    if (connect) {
        uint8_t conn[7] = { 0x64, le[0], le[1], le[2], le[3], le[4], le[5] };
        uint8_t bond[7] = { 0xe6, le[0], le[1], le[2], le[3], le[4], le[5] };
        w1 = write(fd, conn, 7);
        drain_fd(fd, 500);
        w2 = write(fd, bond, 7);
        drain_fd(fd, 1500);
    } else {
        uint8_t disc[7] = { 0x65, le[0], le[1], le[2], le[3], le[4], le[5] };
        w1 = write(fd, disc, 7);
        w2 = 7;
        drain_fd(fd, 400);
    }
    close(fd);
    return (w1 == 7 && w2 == 7) ? 0 : -2;
}

int dreamble_vibrate(const char *mac_str) {
    uint8_t le[6];
    if (parse_mac_le(mac_str, le) < 0) return -1;
    int fd = open("/dev/ble", O_RDWR | O_NONBLOCK);
    if (fd < 0) return -1;
    uint8_t cmd[8] = { 0xc0, le[0], le[1], le[2], le[3], le[4], le[5], 0x01 };
    ssize_t w = write(fd, cmd, 8);
    drain_fd(fd, 250);
    close(fd);
    return (w == 8) ? 0 : -2;
}

int dreamble_set_led(const char *mac_str, int ir_mode, int r, int g, int b) {
    uint8_t le[6];
    if (parse_mac_le(mac_str, le) < 0) return -1;
    int fd = open("/dev/ble", O_RDWR | O_NONBLOCK);
    if (fd < 0) return -1;
    uint8_t cmd[10] = {
        ir_mode ? 0xeb : 0xb0,
        le[0], le[1], le[2], le[3], le[4], le[5],
        (uint8_t)(b & 0xff), (uint8_t)(g & 0xff), (uint8_t)(r & 0xff)
    };
    ssize_t w = write(fd, cmd, 10);
    drain_fd(fd, 500);
    close(fd);
    return (w == 10) ? 0 : -2;
}
