#!/bin/bash
pg_restore -U zinaida -d mydatabase /docker-entrypoint-initdb.d/shop_db.dump
