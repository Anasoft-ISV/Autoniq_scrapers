# backups of pg databases

In pg docker container are initialized multiple databases `POSTGRES_MULTIPLE_DATABASES: 'dummy, keycloak'`

for every database u want to dump and backup is needed to write it into
```
    labels:
      # command to create dumps
      - docker-volume-backup.archive-pre=/bin/sh -c 'mkdir -p /backup && pg_dump -U root dummy > /backup/dummy.sql && pg_dump -U root keycloak > /backup/keycloak.sql'
      # command to remove dumps
      - docker-volume-backup.archive-post=/bin/sh -c 'rm -rf /backup/*'
```


#Fluentd

Flunetd is used for backuping of logs of containers

in /fluentd/fluent.conf:
```
<source>
  @type forward
  port 24224
  bind 0.0.0.0
</source>

<match **>
  @type file
  path /fluentd/log/
  time_slice_wait 5s
  #TODO: make this configurable via env var
  flush_interval 1800s
  utc
  <format>
    @type json
  </format>
</match>
```

for every container to backup logs is neede:
```YAML
logging:
    driver: 'fluentd'
    options:
    fluentd-address: localhost:24224
    tag: docker-volume-backup
depends_on:
    fluentd:
    condition: service_healthy
```


# Delta backup of SeaWeedFS
https://github.com/seaweedfs/seaweedfs/wiki/Async-Backup

for turning on backup run `weed filer.backup`

It goes directly to external file storage 



