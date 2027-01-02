FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    autoconf automake bison bzip2 chrpath cmake coreutils cpio curl cvs \
    debianutils default-jre-headless diffstat flex g++ gawk gcc gcc-multilib \
    git gzip help2man info iputils-ping libegl1-mesa libglib2.0-dev \
    libncurses5-dev libperl4-corelibs-perl libsdl1.2-dev libtool \
    libxml2-utils locales make patch perl pkg-config python-is-python3 \
    python3 python3-git python3-jinja2 python3-pexpect python3-pip \
    python3-subunit quilt sed socat sshpass subversion tar texi2html \
    texinfo unzip wget xterm xz-utils zip zstd lz4 sudo && \
    ln -sf bash /bin/sh && \
    locale-gen en_US.UTF-8 && \
    rm -rf /var/lib/apt/lists/*

ENV LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8

ARG USER_NAME=builder
ARG UID=1000
ARG GID=1000
RUN groupadd -g ${GID} ${USER_NAME} && \
    useradd -m -u ${UID} -g ${GID} -s /bin/bash ${USER_NAME} && \
    echo "${USER_NAME} ALL=(ALL) NOPASSWD: ALL" >> /etc/sudoers

# Android SDK & NDK r28 für gemini5-android-apk Target
USER root
RUN apt-get update && apt-get install -y \
    openjdk-17-jdk-headless && \
    mkdir -p /opt/android-sdk/cmdline-tools && \
    curl -fsSL https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -o /tmp/android-cmdline-tools.zip && \
    unzip -q /tmp/android-cmdline-tools.zip -d /opt/android-sdk/cmdline-tools && \
    mv /opt/android-sdk/cmdline-tools/cmdline-tools /opt/android-sdk/cmdline-tools/11.0 && \
    yes | /opt/android-sdk/cmdline-tools/11.0/bin/sdkmanager --sdk_root=/opt/android-sdk --licenses && \
    /opt/android-sdk/cmdline-tools/11.0/bin/sdkmanager --sdk_root=/opt/android-sdk "platform-tools" "platforms;android-29" "platforms;android-34" "build-tools;34.0.0" "ndk;28.0.13004108" && \
    rm -rf /var/lib/apt/lists/*
ENV ANDROID_HOME=/opt/android-sdk
ENV ANDROID_NDK_HOME=/opt/android-sdk/ndk/28.0.13004108
ENV PATH=${PATH}:/opt/android-sdk/cmdline-tools/11.0/bin:/opt/android-sdk/platform-tools:/opt/android-sdk/build-tools/34.0.0
USER ${USER_NAME}

USER ${USER_NAME}
WORKDIR /home/${USER_NAME}/oe-alliance/build-enviroment
