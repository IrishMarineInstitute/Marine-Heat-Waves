#!/bin/bash
app="marine.heatwaves"
docker build -t ${app} .
docker run -d -p 8001:80 \
	--restart unless-stopped \
	--name=${app} \
	-v $(pwd)/../data:/data:ro \
       	${app}
