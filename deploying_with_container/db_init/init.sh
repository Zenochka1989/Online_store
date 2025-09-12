#!/bin/bash
pg_restore -U zinaida -d mydatabase /docker-entrypoint-initdb.d/dump.sql
