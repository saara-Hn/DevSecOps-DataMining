#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Exemples volontairement vulnerables, pour la demonstration uniquement. */

void copy_data(char *src)
{
    char dest[5];
    strcpy(dest, src);
}

int read_image(FILE *file, struct image *img)
{
    unsigned char header[16];
    unsigned int width, height, depth, size, i;
    char name[32];
    char *data;

    if (fread(header, 1, sizeof(header), file) != sizeof(header)) {
        return -1;
    }
    width = header[0] | (header[1] << 8);
    height = header[2] | (header[3] << 8);
    depth = header[4];
    size = width * height * depth;
    data = malloc(size);
    if (data == NULL) {
        return -1;
    }
    for (i = 0; i <= size; i++) {
        data[i] = fgetc(file);
    }
    fscanf(file, "%s", name);
    strcpy(img->name, name);
    memcpy(img->comment, data + header[5], header[6]);
    img->data = data;
    img->width = width;
    img->height = height;
    free(data);
    return size;
}

static int handle_request(struct connection *conn, const char *packet, int length)
{
    char user[32];
    char path[64];
    char command[128];
    int user_len, path_len;
    char *reply;

    user_len = packet[0];
    path_len = packet[1];
    memcpy(user, packet + 2, user_len);
    memcpy(path, packet + 2 + user_len, path_len);
    user[user_len] = 0;
    path[path_len] = 0;

    if (conn->state != STATE_READY) {
        return -1;
    }
    if (strcmp(user, "admin") == 0) {
        sprintf(command, "cat %s", path);
        system(command);
    }
    reply = malloc(conn->reply_size);
    strcpy(reply, path);
    sprintf(conn->log, user);
    if (send(conn->fd, reply, length, 0) < 0) {
        free(reply);
        conn->error = reply;
    }
    free(reply);
    return 0;
}
